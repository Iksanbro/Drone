# 1.1 — changes since 1.0

## English
**New**
- Projectiles have health and armor: one hit no longer destroys a shell outright. Health comes from the projectile's mass, armor from its toughness — values every Create Big Cannons projectile and every addon's already has.
- Damage takes mass away, the way CBC does when a shell goes through blocks: a battered shell flies on lighter and penetrates less. Heavy shells get more health per unit of mass.
- Out of the box (AP autocannon hits / HE autocannon blasts): HE, shrapnel, smoke, fluid and mortar shells 1 / 1, mortar stone 1 / 2, solid shot 2 / 3, AP shell 3 / 4, AP shot 4 / 6.
- Sparks and a clang show a hit the shell lived through.
- Config: `projectilesHaveHealth`, `healthPerMass`, `healthMassExponent`, `hitDamage`, `fragmentDamage`, `explosionDamage`, `armorStrength`, `penetrationAgainstArmor`, `otherProjectileMass`, `otherProjectileToughness`. `projectilesHaveHealth = false` brings back the 1.0 behaviour.

**Changed**
- A direct hit deals the hitting projectile's mass × closing speed; an explosion deals its power, full at the centre and half at the edge, instead of setting off everything in its radius.
- A fragment that hits a projectile is spent and no longer hits several projectiles.
- Rockets of other mods (CBC Enchanced Shells) count as mass 2, armor 1.
- New icon: an Enchanced Shells rocket bursting in mid-air.

## Русский
**Новое**
- У снарядов есть здоровье и броня: одно попадание больше не уничтожает снаряд сразу. Здоровье берётся из массы снаряда, броня — из его прочности (toughness): эти значения уже есть у каждого снаряда Create Big Cannons и аддонов.
- Урон отнимает массу, как CBC при пробитии блоков: побитый снаряд летит дальше легче и хуже пробивает. Тяжёлые снаряды получают больше здоровья на единицу массы.
- По умолчанию (бронебойных попаданий автопушки / взрывов фугасного патрона): фугасный, шрапнельный, дымовой, жидкостный, миномётный снаряды 1 / 1, каменное ядро 1 / 2, болванка 2 / 3, бронебойный снаряд 3 / 4, бронебойная болванка 4 / 6.
- Пережитое попадание видно по искрам и звону.
- Настройки: `projectilesHaveHealth`, `healthPerMass`, `healthMassExponent`, `hitDamage`, `fragmentDamage`, `explosionDamage`, `armorStrength`, `penetrationAgainstArmor`, `otherProjectileMass`, `otherProjectileToughness`. `projectilesHaveHealth = false` возвращает поведение 1.0.

**Изменено**
- Прямое попадание наносит урон по массе попавшего снаряда × скорость сближения; взрыв — по своей силе, полный в центре и вдвое меньше на краю, а не подрывает всё в радиусе.
- Осколок, попавший в снаряд, тратится и больше не сбивает несколько снарядов подряд.
- Ракеты других модов (CBC Enchanced Shells) считаются массой 2 с бронёй 1.
- Новая иконка: ракета Enchanced Shells, разрывающаяся в воздухе.
