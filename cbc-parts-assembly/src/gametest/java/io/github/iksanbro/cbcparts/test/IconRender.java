package io.github.iksanbro.cbcparts.test;

import com.mojang.blaze3d.pipeline.TextureTarget;
import com.mojang.blaze3d.platform.Lighting;
import com.mojang.blaze3d.platform.NativeImage;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexSorting;
import com.mojang.math.Axis;
import io.github.iksanbro.cbcparts.CBCPartsAssembly;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.function.Consumer;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.Difficulty;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import org.joml.Matrix4f;
import org.joml.Matrix4fStack;

/**
 * Run with -Dcbcparts.renderIcons=&lt;folder&gt; (./gradlew runIconRender under Xvfb): renders items and
 * blocks of the game, with their own models and textures, into transparent PNGs for the mod icons
 * (mod-icons/draw_icons.py puts them on the badge), then quits.
 */
@EventBusSubscriber(modid = CBCPartsAssembly.MOD_ID, value = Dist.CLIENT)
public final class IconRender {
    private IconRender() {}

    static final int SIZE = 1024;
    private static int step;
    private static int wait;
    private static int titleTicks;

    private static void log(String s, Object... a) {
        CBCPartsAssembly.LOGGER.info("[icons] " + s, a);
    }

    @SubscribeEvent
    public static void tick(ClientTickEvent.Post event) {
        String dir = System.getProperty("cbcparts.renderIcons");
        if (dir == null) return;
        Minecraft mc = Minecraft.getInstance();
        if (wait > 0) {
            wait--;
            return;
        }
        try {
            switch (step) {
                case 0 -> {
                    if (!(mc.screen instanceof TitleScreen) || mc.getOverlay() != null || titleTicks++ < 40) return;
                    mc.createWorldOpenFlows().createFreshLevel("icons",
                            new LevelSettings("icons", GameType.CREATIVE, false, Difficulty.PEACEFUL, true, new GameRules(), WorldDataConfiguration.DEFAULT),
                            new WorldOptions(1L, false, false),
                            provider -> provider.lookupOrThrow(Registries.WORLD_PRESET).getOrThrow(WorldPresets.FLAT).value().createWorldDimensions(),
                            new TitleScreen());
                    step = 1;
                }
                case 1 -> {
                    if (mc.level == null || mc.player == null || mc.screen != null) return;
                    step = 2;
                    wait = 60;
                }
                case 2 -> {
                    Path out = Path.of(dir);
                    Files.createDirectories(out);
                    item(out.resolve("create_wrench.png"), "create:wrench", 0);
                    item(out.resolve("heavy_missile.png"), "cbc_enhanced_shells:heavy_missile_mk5", 0);
                    item(out.resolve("small_missile.png"), "cbc_enhanced_shells:small_missile_he_mk5", 0);
                    autocannon(out.resolve("autocannon.png"));
                    // the rocket of CBC Enchanced Shells, top to bottom: nose cone, payload shell, fuselage;
                    // in two pieces so the icon can show it bursting in the middle
                    stack(out.resolve("rocket_top.png"), 4.2f,
                            "cbc_enhanced_shells:he_shell_mk5[facing=up]", "cbc_enhanced_shells:nose_cone_steel[facing=up]");
                    stack(out.resolve("rocket_bottom.png"), 4.2f,
                            "cbc_enhanced_shells:rocket_fuselage[axis=y]", "cbc_enhanced_shells:rocket_fuselage[axis=y]");
                    log("done");
                    mc.stop();
                    step = 3;
                }
                default -> {
                }
            }
        } catch (Throwable t) {
            CBCPartsAssembly.LOGGER.error("[icons] failed at step {}", step, t);
            mc.stop();
            step = 99;
        }
    }

    /** One item as the inventory shows it, filling the picture. */
    static void item(Path file, String id, float spin) {
        ItemStack stack = new ItemStack(BuiltInRegistries.ITEM.get(ResourceLocation.parse(id)));
        if (stack.isEmpty()) {
            log("no item {}", id);
            return;
        }
        render(file, g -> {
            g.pose().pushPose();
            float k = SIZE / 16f;
            g.pose().scale(k, k, k);
            g.renderItem(stack, 0, 0);
            g.pose().popPose();
        });
    }

    /** An autocannon of Create Big Cannons, block by block (breech, recoil spring, barrels) in the inventory view. */
    static void autocannon(Path file) {
        String[] blocks = {
                "createbigcannons:steel_autocannon_breech[facing=east,handle=true]",
                "createbigcannons:steel_autocannon_recoil_spring[facing=east]",
                "createbigcannons:steel_autocannon_barrel[facing=east,assembled=false,end=nothing]",
                "createbigcannons:steel_autocannon_barrel[facing=east,assembled=false,end=nothing]",
                "createbigcannons:steel_autocannon_barrel[facing=east,assembled=false,end=flanged]",
        };
        render(file, g -> {
            Minecraft mc = Minecraft.getInstance();
            PoseStack pose = g.pose();
            pose.pushPose();
            pose.translate(SIZE / 2f, SIZE / 2f, 0);
            float k = SIZE / 6.2f;
            pose.scale(k, -k, k);
            pose.mulPose(Axis.XP.rotationDegrees(30));
            pose.mulPose(Axis.YP.rotationDegrees(225));
            pose.translate(-blocks.length / 2f, -0.5f, -0.5f);
            Lighting.setupFor3DItems();
            MultiBufferSource.BufferSource buffers = mc.renderBuffers().bufferSource();
            for (int i = 0; i < blocks.length; i++) {
                BlockState state = parse(blocks[i]);
                pose.pushPose();
                pose.translate(i, 0, 0);
                mc.getBlockRenderer().renderSingleBlock(state, pose, buffers, 0xF000F0, OverlayTexture.NO_OVERLAY);
                pose.popPose();
            }
            buffers.endBatch();
            pose.popPose();
        });
    }

    /** Blocks stacked upwards (first at the bottom), in the inventory view. */
    static void stack(Path file, float blocksAcross, String... blocks) {
        render(file, g -> {
            Minecraft mc = Minecraft.getInstance();
            PoseStack pose = g.pose();
            pose.pushPose();
            pose.translate(SIZE / 2f, SIZE / 2f, 0);
            float k = SIZE / blocksAcross;
            pose.scale(k, -k, k);
            pose.mulPose(Axis.XP.rotationDegrees(30));
            pose.mulPose(Axis.YP.rotationDegrees(225));
            pose.translate(-0.5f, -blocks.length / 2f, -0.5f);
            Lighting.setupFor3DItems();
            MultiBufferSource.BufferSource buffers = mc.renderBuffers().bufferSource();
            for (int i = 0; i < blocks.length; i++) {
                pose.pushPose();
                pose.translate(0, i, 0);
                mc.getBlockRenderer().renderSingleBlock(parse(blocks[i]), pose, buffers, 0xF000F0, OverlayTexture.NO_OVERLAY);
                pose.popPose();
            }
            buffers.endBatch();
            pose.popPose();
        });
    }

    static BlockState parse(String s) {
        try {
            return net.minecraft.commands.arguments.blocks.BlockStateParser
                    .parseForBlock(BuiltInRegistries.BLOCK.asLookup(), s, false).blockState();
        } catch (Exception e) {
            throw new IllegalArgumentException(s, e);
        }
    }

    /** Renders into an off-screen buffer cleared to transparent and saves it as a PNG. */
    static void render(Path file, Consumer<GuiGraphics> draw) {
        Minecraft mc = Minecraft.getInstance();
        TextureTarget target = new TextureTarget(SIZE, SIZE, true, Minecraft.ON_OSX);
        target.setClearColor(0, 0, 0, 0);
        target.clear(Minecraft.ON_OSX);
        target.bindWrite(true);
        Matrix4f oldProj = RenderSystem.getProjectionMatrix();
        VertexSorting oldSort = RenderSystem.getVertexSorting();
        RenderSystem.setProjectionMatrix(new Matrix4f().setOrtho(0, SIZE, SIZE, 0, 1000, 41000), VertexSorting.ORTHOGRAPHIC_Z);
        Matrix4fStack mv = RenderSystem.getModelViewStack();
        mv.pushMatrix();
        mv.identity();
        mv.translate(0, 0, -21000);
        RenderSystem.applyModelViewMatrix();
        GuiGraphics g = new GuiGraphics(mc, mc.renderBuffers().bufferSource());
        draw.accept(g);
        g.flush();
        mv.popMatrix();
        RenderSystem.applyModelViewMatrix();
        RenderSystem.setProjectionMatrix(oldProj, oldSort);
        try (NativeImage img = new NativeImage(SIZE, SIZE, false)) {
            RenderSystem.bindTexture(target.getColorTextureId());
            img.downloadTexture(0, false);
            img.flipY();
            img.writeToFile(file);
            log("rendered {}", file.getFileName());
        } catch (Exception e) {
            throw new RuntimeException(e);
        } finally {
            target.destroyBuffers();
            mc.getMainRenderTarget().bindWrite(true);
        }
    }
}
