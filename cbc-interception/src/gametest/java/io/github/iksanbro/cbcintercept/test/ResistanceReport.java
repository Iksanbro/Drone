package io.github.iksanbro.cbcintercept.test;

import io.github.iksanbro.cbcintercept.CBCInterception;
import io.github.iksanbro.cbcintercept.Detonation;
import io.github.iksanbro.cbcintercept.Interception;
import io.github.iksanbro.cbcintercept.ProjectileHealth;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;
import rbasamoyai.createbigcannons.munitions.AbstractCannonProjectile;
import rbasamoyai.createbigcannons.munitions.autocannon.AbstractAutocannonProjectile;

/**
 * A measurement and a check: how many AP autocannon rounds, and how many HE autocannon rounds
 * exploding next to it, every Create Big Cannons projectile takes. Each target hangs in the air (it
 * drifts slowly), shots come one at a time; the log gets one "[report]" line per target.
 */
@GameTestHolder(CBCInterception.MOD_ID)
@PrefixGameTestTemplate(false)
public final class ResistanceReport {
    /** Speed of the AP round, blocks per tick (the target is almost still, so this is the closing speed). */
    static final double AP_SPEED = 6;
    /** Distance from the target's centre to the explosion. */
    static final double BLAST_DISTANCE = 1.5;
    static final int MAX_SHOTS = 60, INTERVAL = 5;

    /**
     * Hits / blasts each CBC projectile must take: asked for, and what the default coefficients give
     * (no one set of coefficients gives all of it: the AP shell takes 4 blasts, not 5). The traffic
     * cone is left out: it takes more than {@link #MAX_SHOTS}.
     */
    static final java.util.Map<String, int[]> EXPECTED = java.util.Map.ofEntries(
            java.util.Map.entry("he_shell", new int[] {1, 1}), java.util.Map.entry("shrapnel_shell", new int[] {1, 1}),
            java.util.Map.entry("smoke_shell", new int[] {1, 1}), java.util.Map.entry("fluid_shell", new int[] {1, 1}),
            java.util.Map.entry("drop_mortar_shell", new int[] {1, 1}), java.util.Map.entry("shot", new int[] {2, 3}),
            java.util.Map.entry("ap_shell", new int[] {3, 4}), java.util.Map.entry("ap_shot", new int[] {4, 6}),
            java.util.Map.entry("mortar_stone", new int[] {1, 2}),
            java.util.Map.entry("ap_autocannon", new int[] {1, 1}), java.util.Map.entry("flak_autocannon", new int[] {1, 1}),
            java.util.Map.entry("machine_gun_bullet", new int[] {1, 1}));

    private static List<String> targets(ServerLevel level) {
        List<String> ids = new ArrayList<>();
        for (EntityType<?> type : BuiltInRegistries.ENTITY_TYPE) {
            ResourceLocation id = BuiltInRegistries.ENTITY_TYPE.getKey(type);
            if (!id.getNamespace().equals("createbigcannons")) continue;
            Entity e = type.create(level);
            if (e != null && Interception.isProjectile(e)) ids.add(id.toString());
        }
        return ids;
    }

    private static Entity create(ServerLevel level, String id) {
        return BuiltInRegistries.ENTITY_TYPE.get(ResourceLocation.parse(id)).create(level);
    }

    /** Puts a slowly drifting target at {@code at}. */
    private static Entity target(ServerLevel level, String id, Vec3 at) {
        Entity e = create(level, id);
        e.moveTo(at.x, at.y, at.z, 0, 0);
        Vec3 drift = new Vec3(0, 0, 0.02);
        e.setDeltaMovement(drift);
        e.setNoGravity(true);
        if (e instanceof AbstractAutocannonProjectile round) round.setLifetime(10000);
        if (e instanceof AbstractCannonProjectile p) p.setOrientation(drift.normalize());
        level.addFreshEntity(e);
        return e;
    }

    private interface Shot {
        void fire(ServerLevel level, Entity target);
    }

    private static void measure(GameTestHelper helper, String kind, String what, Shot shot) {
        ServerLevel level = helper.getLevel();
        List<String> ids = targets(level);
        int n = ids.size();
        Entity[] targets = new Entity[n];
        float[] mass0 = new float[n];
        int[] shots = new int[n];
        String[] result = new String[n];
        List<List<String>> masses = new ArrayList<>();
        for (int i = 0; i < n; i++) {
            // one column per target, 25 blocks apart: a shell going off does not reach the next one
            targets[i] = target(level, ids.get(i), helper.absoluteVec(new Vec3(24, 10 + i * 25, 8)));
            mass0[i] = ProjectileHealth.health(targets[i]);
            masses.add(new ArrayList<>());
        }
        int[] tick = {0};
        helper.onEachTick(() -> {
            if (++tick[0] < 4 || tick[0] % INTERVAL != 0) return;
            boolean done = true;
            for (int i = 0; i < n; i++) {
                if (result[i] != null) continue;
                Entity t = targets[i];
                if (t.isRemoved()) {
                    result[i] = String.valueOf(shots[i]);
                    continue;
                }
                if (shots[i] > 0) masses.get(i).add(String.format(Locale.ROOT, "%.2f", ProjectileHealth.health(t)));
                if (shots[i] >= MAX_SHOTS) {
                    result[i] = ">" + MAX_SHOTS;
                    continue;
                }
                done = false;
                shots[i]++;
                shot.fire(level, t);
            }
            if (!done) return;
            List<String> wrong = new ArrayList<>();
            for (int i = 0; i < n; i++) {
                int[] expected = EXPECTED.get(ResourceLocation.parse(ids.get(i)).getPath());
                if (expected != null && (kind.equals("AP") || what.equals("cbcmodernwarfare:he_autocannon"))
                        && !String.valueOf(expected[kind.equals("AP") ? 0 : 1]).equals(result[i]))
                    wrong.add(ids.get(i) + " took " + result[i] + ", expected " + expected[kind.equals("AP") ? 0 : 1]);
                Entity probe = create(level, ids.get(i));
                CBCInterception.LOGGER.info("[report] {} | {} | {} | health {} | armor {} | shots {} | health after each {}",
                        kind, what, ids.get(i), String.format(Locale.ROOT, "%.2f", mass0[i]),
                        String.format(Locale.ROOT, "%.2f", ProjectileHealth.toughness(probe)), result[i], masses.get(i));
                if (!targets[i].isRemoved()) targets[i].discard();
            }
            helper.assertTrue(wrong.isEmpty(), kind + " " + what + ": " + wrong);
            helper.succeed();
        });
    }

    /** AP autocannon rounds flying straight into the target. */
    @GameTest(template = "flight", batch = "report_ap", timeoutTicks = 600)
    public static void reportApRounds(GameTestHelper helper) {
        measure(helper, "AP", "createbigcannons:ap_autocannon", (level, t) -> {
            Entity round = create(level, "createbigcannons:ap_autocannon");
            // far enough to be armed (2 ticks of flight) before it gets there
            Vec3 at = t.position().add(-AP_SPEED * 3.5, 0, 0);
            round.moveTo(at.x, at.y, at.z, 0, 0);
            round.setDeltaMovement(new Vec3(AP_SPEED, 0, 0));
            round.setNoGravity(true);
            ((AbstractAutocannonProjectile) round).setLifetime(40);
            ((AbstractCannonProjectile) round).setOrientation(new Vec3(1, 0, 0));
            level.addFreshEntity(round);
        });
    }

    private static void reportHe(GameTestHelper helper, String id) {
        if (BuiltInRegistries.ENTITY_TYPE.getOptional(ResourceLocation.parse(id)).isEmpty()) {
            helper.succeed();
            return;
        }
        measure(helper, "HE", id, (level, t) -> {
            Entity round = create(level, id);
            Vec3 at = t.position().add(-BLAST_DISTANCE, 0, 0);
            round.moveTo(at.x, at.y, at.z, 0, 0);
            // flying at the target, not with it: not one volley
            round.setDeltaMovement(new Vec3(5, 0, 0));
            Detonation.setOff(level, round, at);
        });
    }

    @GameTest(template = "flight", batch = "report_he_nw", timeoutTicks = 600)
    public static void reportNeoWarfareHe(GameTestHelper helper) {
        reportHe(helper, "cbcmodernwarfare:he_autocannon");
    }

    @GameTest(template = "flight", batch = "report_he_at", timeoutTicks = 600, required = false)
    public static void reportAdvancedTechnologiesHe(GameTestHelper helper) {
        reportHe(helper, "cbc_at:he_projectile");
    }
}
