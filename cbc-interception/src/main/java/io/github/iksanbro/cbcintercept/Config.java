package io.github.iksanbro.cbcintercept;

import net.neoforged.neoforge.common.ModConfigSpec;

public final class Config {
    private Config() {}

    private static final ModConfigSpec.Builder BUILDER = new ModConfigSpec.Builder();

    public static final ModConfigSpec.BooleanValue ENABLED = BUILDER
            .comment("Cannon projectiles that meet in flight hit each other: shells, autocannon and machine gun",
                    "rounds, rockets and missiles of Create Big Cannons and its addons.")
            .define("projectilesCollide", true);

    public static final ModConfigSpec.DoubleValue EXTRA_HIT_RADIUS = BUILDER
            .comment("Blocks added to the size of the two projectiles when checking whether they met.",
                    "0 = only touching projectiles collide; larger values make shooting down easier.")
            .defineInRange("extraHitRadius", 0.5, 0.0, 8.0);

    public static final ModConfigSpec.BooleanValue FRAGMENTS = BUILDER
            .comment("Fragments of flak, shrapnel, grapeshot and similar bursts hit projectiles too.")
            .define("fragmentsHitProjectiles", true);

    public static final ModConfigSpec.BooleanValue EXPLOSIONS = BUILDER
            .comment("Projectiles inside the radius of an explosion are set off by it.",
                    "A projectile flying along with the one that exploded (same volley) is not affected.")
            .define("explosionsHitProjectiles", true);

    public static final ModConfigSpec.BooleanValue PROXIMITY_FUZES = BUILDER
            .comment("An armed proximity fuze also goes off when an enemy projectile passes within its",
                    "detonation distance (Create Big Cannons only reacts to living things and vehicles).")
            .define("proximityFuzesReactToProjectiles", true);

    public static final ModConfigSpec.BooleanValue HEALTH = BUILDER
            .comment("Projectiles have health and armor. Health is the projectile's mass (durability_mass of",
                    "Create Big Cannons), armor is its toughness. Hits take health away and the projectile gets",
                    "lighter; it goes off or breaks apart when no health is left.",
                    "false = any hit, fragment or explosion sets a projectile off at once.")
            .define("projectilesHaveHealth", true);

    public static final ModConfigSpec.DoubleValue HEALTH_PER_MASS = BUILDER
            .comment("Health per unit of mass.")
            .defineInRange("healthPerMass", 1.0, 0.01, 1000.0);

    public static final ModConfigSpec.DoubleValue HIT_DAMAGE = BUILDER
            .comment("Damage of a direct hit: mass of the hitting projectile x closing speed (blocks per tick) x this.")
            .defineInRange("hitDamage", 1.0, 0.0, 1000.0);

    public static final ModConfigSpec.DoubleValue FRAGMENT_DAMAGE = BUILDER
            .comment("Damage of a fragment: its mass x closing speed (blocks per tick) x this.")
            .defineInRange("fragmentDamage", 1.0, 0.0, 1000.0);

    public static final ModConfigSpec.DoubleValue EXPLOSION_DAMAGE = BUILDER
            .comment("Damage of an explosion: its power x this at the centre, half as much at the edge.")
            .defineInRange("explosionDamage", 3.0, 0.0, 1000.0);

    public static final ModConfigSpec.DoubleValue ARMOR_STRENGTH = BUILDER
            .comment("Damage is divided by (1 + armor x this). Against a hit, armor is the toughness minus the",
                    "penetration of whatever hit; against an explosion, the whole toughness.",
                    "0.5 = armor 2 halves the damage; 0 = armor does nothing.")
            .defineInRange("armorStrength", 0.5, 0.0, 100.0);

    public static final ModConfigSpec.DoubleValue OTHER_MASS = BUILDER
            .comment("Mass of projectiles that have none of their own (rockets and missiles of other mods).")
            .defineInRange("otherProjectileMass", 4.0, 0.01, 1000.0);

    public static final ModConfigSpec.DoubleValue OTHER_TOUGHNESS = BUILDER
            .comment("Toughness (armor) of projectiles that have none of their own.")
            .defineInRange("otherProjectileToughness", 1.0, 0.0, 1000.0);

    public static final ModConfigSpec SPEC = BUILDER.build();
}
