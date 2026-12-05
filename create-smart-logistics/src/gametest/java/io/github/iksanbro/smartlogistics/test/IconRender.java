package io.github.iksanbro.smartlogistics.test;

import com.mojang.blaze3d.pipeline.TextureTarget;
import com.mojang.blaze3d.platform.Lighting;
import com.mojang.blaze3d.platform.NativeImage;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexSorting;
import com.mojang.math.Axis;
import io.github.iksanbro.smartlogistics.SmartLogistics;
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
 * Run with -Dsmartlogistics.renderIcons=&lt;folder&gt; (./gradlew runIconRender under Xvfb): renders items and
 * blocks of the game, with their own models and textures, into transparent PNGs for the mod icons
 * (mod-icons/draw_icons.py puts them on the badge), then quits.
 */
@EventBusSubscriber(modid = SmartLogistics.MOD_ID, value = Dist.CLIENT)
public final class IconRender {
    private IconRender() {}

    static final int SIZE = 1024;
    private static int step;
    private static int wait;
    private static int titleTicks;

    private static void log(String s, Object... a) {
        SmartLogistics.LOGGER.info("[icons] " + s, a);
    }

    @SubscribeEvent
    public static void tick(ClientTickEvent.Post event) {
        String dir = System.getProperty("smartlogistics.renderIcons");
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
                    item(out.resolve("smart_frogport.png"), "smartlogistics:smart_frogport", 0);
                    log("done");
                    mc.stop();
                    step = 3;
                }
                default -> {
                }
            }
        } catch (Throwable t) {
            SmartLogistics.LOGGER.error("[icons] failed at step {}", step, t);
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
