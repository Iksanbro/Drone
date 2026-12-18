# Changelog

## 1.1 Release

### Added
- **Projectile health and armor.** A hit no longer destroys a projectile at once.
  - Health comes from the projectile's mass (mass ^ 1.32), so heavy shells last longer.
  - Armor comes from its toughness and cuts damage from hits and explosions.
  - Damage takes mass away: a battered shell flies on lighter and penetrates less.
- Sparks and a clang show a hit the projectile survived.
- New config options: `projectilesHaveHealth`, `healthPerMass`, `healthMassExponent`, `hitDamage`, `fragmentDamage`, `explosionDamage`, `armorStrength`, `penetrationAgainstArmor`, `otherProjectileMass`, `otherProjectileToughness`.

### Changed
- How much CBC's shells now take (AP autocannon hits / HE autocannon blasts):
  - HE, shrapnel, smoke, fluid and mortar shells: 1 / 1;
  - mortar stone: 1 / 2;
  - solid shot: 2 / 3;
  - AP shell: 3 / 4;
  - AP shot: 4 / 6.
- Damage depends on what hits:
  - a direct hit deals the attacker's mass × closing speed;
  - an explosion deals its power, full at the centre and half at the edge.
- A fragment that hits a projectile is spent.

### Notes
- `projectilesHaveHealth = false` brings back the 1.0 behaviour: any hit sets a projectile off.
- If you ran a 1.1 test build, delete `cbcintercept-server.toml` so the new defaults apply.

## 1.0 Release
- First release: projectiles of Create Big Cannons and its addons can be shot down by direct hits, fragments, explosions and proximity fuzes.
