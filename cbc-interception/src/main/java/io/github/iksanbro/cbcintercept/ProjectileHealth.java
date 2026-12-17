package io.github.iksanbro.cbcintercept;

import java.lang.reflect.Method;
import java.util.Map;
import java.util.Optional;
import java.util.WeakHashMap;
import net.minecraft.world.entity.Entity;
import rbasamoyai.createbigcannons.index.CBCMunitionPropertiesHandlers;
import rbasamoyai.createbigcannons.munitions.AbstractCannonProjectile;
import rbasamoyai.createbigcannons.munitions.config.components.BallisticPropertiesComponent;
import rbasamoyai.ritchiesprojectilelib.projectile_burst.ProjectileBurst;

/**
 * Health and armor of projectiles in flight, from the values every Create Big Cannons projectile has
 * (its own and those of the addons).
 *
 * <ul>
 * <li><b>Health</b> comes from the projectile's mass ({@code durability_mass}):
 * {@link Config#HEALTH_PER_MASS} x mass ^ {@link Config#HEALTH_EXPONENT}. Damage takes mass away, the way CBC itself does when a projectile
 * goes through blocks or hits a mob: a battered shell is lighter and penetrates less. When no health
 * is left, the projectile goes off or breaks apart.</li>
 * <li><b>Armor</b> is the projectile's {@code toughness}. Against a hit, the attacker's
 * {@code penetration} times {@link Config#PENETRATION} is taken off it. Damage is divided by
 * {@code 1 + armor * }{@link Config#ARMOR_STRENGTH}.</li>
 * </ul>
 *
 * <p>Projectiles of other mods added by tag (rockets of CBC Enchanced Shells) have no such values:
 * they get {@link Config#OTHER_MASS} and {@link Config#OTHER_TOUGHNESS}, and their damage is counted
 * here.
 */
public final class ProjectileHealth {
    private ProjectileHealth() {}

    /** Penetration of projectiles that are not CBC projectiles (the usual CBC value). */
    static final float OTHER_PENETRATION = 1;
    /** Fragments of a burst type CBC has no values for (CBC's flak fragments). */
    static final BallisticPropertiesComponent DEFAULT_FRAGMENT = new BallisticPropertiesComponent(0, 0, false, 0.75f, 0.5f, 0.5f, 0);

    /** {@code AbstractCannonProjectile.getBallisticProperties()}, found once (empty if it cannot be used). */
    private static volatile Optional<Method> ballisticsMethod;
    /** Damage taken by projectiles that have no mass to take it from. */
    private static final Map<Entity, Float> DAMAGE_TAKEN = new WeakHashMap<>();

    /** Mass the projectile hits with. */
    public static float mass(Entity e) {
        if (e instanceof AbstractCannonProjectile p) return p.getProjectileMass();
        return Config.OTHER_MASS.get().floatValue();
    }

    /** Health of a projectile of this mass. */
    public static float healthOfMass(double mass) {
        return (float) (Config.HEALTH_PER_MASS.get() * Math.pow(Math.max(0, mass), Config.HEALTH_EXPONENT.get()));
    }

    /** Mass that has this much health. */
    static float massOfHealth(double health) {
        return (float) Math.pow(Math.max(0, health) / Config.HEALTH_PER_MASS.get(), 1 / Config.HEALTH_EXPONENT.get());
    }

    /** Health left. */
    public static float health(Entity e) {
        if (e instanceof AbstractCannonProjectile p) return healthOfMass(p.getProjectileMass());
        Float taken;
        synchronized (DAMAGE_TAKEN) {
            taken = DAMAGE_TAKEN.get(e);
        }
        return Math.max(0, healthOfMass(Config.OTHER_MASS.get()) - (taken == null ? 0 : taken));
    }

    /** Armor: the projectile's toughness. */
    public static float toughness(Entity e) {
        BallisticPropertiesComponent b = ballistics(e);
        return b != null ? Math.max(0, b.toughness()) : Config.OTHER_TOUGHNESS.get().floatValue();
    }

    public static float penetration(Entity e) {
        BallisticPropertiesComponent b = ballistics(e);
        return b != null ? Math.max(0, b.penetration()) : OTHER_PENETRATION;
    }

    /** Share of the damage that gets through this much armor. */
    public static double armorFactor(double armor) {
        return 1 / (1 + Math.max(0, armor) * Config.ARMOR_STRENGTH.get());
    }

    /** Damage {@code target} takes when {@code attacker} hits it at {@code speed} blocks per tick. */
    public static double hitDamage(Entity attacker, Entity target, double speed) {
        return mass(attacker) * speed * Config.HIT_DAMAGE.get()
                * armorFactor(toughness(target) - penetration(attacker) * Config.PENETRATION.get());
    }

    /** Damage {@code target} takes from one fragment of {@code burst} hitting it at {@code speed} blocks per tick. */
    public static double fragmentDamage(ProjectileBurst burst, Entity target, double speed) {
        BallisticPropertiesComponent fragment = fragments(burst);
        return Math.max(0, fragment.durabilityMass()) * speed * Config.FRAGMENT_DAMAGE.get()
                * armorFactor(toughness(target) - Math.max(0, fragment.penetration()) * Config.PENETRATION.get());
    }

    /**
     * Damage {@code target} takes from an explosion of {@code power} (its radius for entities) at
     * {@code distance}: full at the centre, half at the edge, against the whole armor.
     */
    public static double explosionDamage(Entity target, double power, double distance) {
        double falloff = 1 - 0.5 * Math.min(1, distance / Math.max(power, 1e-3));
        return power * Config.EXPLOSION_DAMAGE.get() * falloff * armorFactor(toughness(target));
    }

    /**
     * Takes {@code amount} of health away. Returns true when nothing is left: then the projectile is
     * left as it is, for the caller to set off.
     */
    public static boolean damage(Entity e, double amount) {
        if (amount <= 0) return false;
        if (amount >= health(e) - 1e-4) return true;
        if (e instanceof AbstractCannonProjectile p) {
            p.setProjectileMass(massOfHealth(health(e) - amount));
        } else {
            synchronized (DAMAGE_TAKEN) {
                DAMAGE_TAKEN.merge(e, (float) amount, Float::sum);
            }
        }
        return false;
    }

    /** Ballistic values of a CBC projectile ({@code getBallisticProperties} is protected), or null. */
    public static BallisticPropertiesComponent ballistics(Entity e) {
        if (!(e instanceof AbstractCannonProjectile)) return null;
        Optional<Method> method = ballisticsMethod;
        if (method == null) ballisticsMethod = method = findBallistics();
        if (method.isEmpty()) return null;
        try {
            return (BallisticPropertiesComponent) method.get().invoke(e);
        } catch (ReflectiveOperationException | RuntimeException | LinkageError ex) {
            return null;
        }
    }

    private static Optional<Method> findBallistics() {
        try {
            Method m = AbstractCannonProjectile.class.getDeclaredMethod("getBallisticProperties");
            m.setAccessible(true);
            return Optional.of(m);
        } catch (ReflectiveOperationException | RuntimeException e) {
            CBCInterception.LOGGER.warn("Cannot read the ballistic values of projectiles, all of them use the defaults: {}", e.toString());
            return Optional.empty();
        }
    }

    /** Ballistic values of the fragments of a burst (flak, shrapnel, grapeshot and the addons' bursts). */
    static BallisticPropertiesComponent fragments(ProjectileBurst burst) {
        try {
            BallisticPropertiesComponent b = CBCMunitionPropertiesHandlers.PROJECTILE_BURST.getPropertiesOf(burst).ballistics();
            return b != null ? b : DEFAULT_FRAGMENT;
        } catch (RuntimeException | LinkageError e) {
            return DEFAULT_FRAGMENT;
        }
    }
}
