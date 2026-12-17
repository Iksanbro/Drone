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
            .comment("Health = healthPerMass x mass ^ healthMassExponent.")
            .defineInRange("healthPerMass", 1.0, 0.01, 1000.0);

    public static final ModConfigSpec.DoubleValue HEALTH_EXPONENT = BUILDER
            .comment("Above 1, heavy projectiles get more health per unit of mass than light ones.")
            .defineInRange("healthMassExponent", 1.32, 0.1, 4.0);

    public static final ModConfigSpec.DoubleValue HIT_DAMAGE = BUILDER
            .comment("Damage of a direct hit: mass of the hitting projectile x closing speed (blocks per tick) x this.")
            .defineInRange("hitDamage", 0.565, 0.0, 1000.0);

    public static final ModConfigSpec.DoubleValue FRAGMENT_DAMAGE = BUILDER
            .comment("Damage of a fragment: its mass x closing speed (blocks per tick) x this.")
            .defineInRange("fragmentDamage", 0.5, 0.0, 1000.0);

    public static final ModConfigSpec.DoubleValue EXPLOSION_DAMAGE = BUILDER
            .comment("Damage of an explosion: its power x this at the centre, half as much at the edge.")
            .defineInRange("explosionDamage", 1.27, 0.0, 1000.0);

    public static final ModConfigSpec.DoubleValue ARMOR_STRENGTH = BUILDER
            .comment("Damage is divided by (1 + armor x this); armor is the toughness. 0 = armor does nothing.")
            .defineInRange("armorStrength", 0.6, 0.0, 100.0);

    public static final ModConfigSpec.DoubleValue PENETRATION = BUILDER
            .comment("Against a hit, armor is toughness - penetration of whatever hit x this.",
                    "0 = penetration does not matter (the default), 1 = it takes off its full value.")
            .defineInRange("penetrationAgainstArmor", 0.0, 0.0, 10.0);

    public static final ModConfigSpec.DoubleValue OTHER_MASS = BUILDER
            .comment("Mass of projectiles that have none of their own (rockets and missiles of other mods).")
            .defineInRange("otherProjectileMass", 2.0, 0.01, 1000.0);

    public static final ModConfigSpec.DoubleValue OTHER_TOUGHNESS = BUILDER
            .comment("Toughness (armor) of projectiles that have none of their own.")
            .defineInRange("otherProjectileToughness", 1.0, 0.0, 1000.0);

    public static final ModConfigSpec SPEC = BUILDER.build();
}
