# Иконки модов

`python3 mod-icons/draw_icons.py [мод ...]` (нужны numpy и Pillow) собирает иконки модов: круглый голубой значок (белое кольцо, мягкая светящаяся сетка, прозрачные углы — фон подогнан под образец по замерам цвета) и предметы мода в том виде, как их рисует игра, плюс 2D-эффекты (взрыв, дым, обломки, стрелка).

- **Create: Smart Logistics** — умный кваквапорт.
- **CBC Parts Assembly** — автопушка CBC (казённик, пружина отката, стволы), на которую указывает стрелка от гаечного ключа Create.
- **CBC Interception** — ракета CBC Enchanced Shells (обтекатель, боеголовка, фюзеляж), разрывающаяся посередине: огненный шар из клубов, дым, искры, обломки.
- **Weather Physics Sable Fix** — торнадо с иконки Weather Physics (автор Killey, MIT; `sources/weather_physics_icon.png`: дирижабль убран, закрытая им часть воронки восстановлена — каждая строка воронки растянута на полную ширину плавного силуэта) и гаечный ключ.

Картинки предметов в `renders/` рендерит сама игра, с их собственными моделями и текстурами, на прозрачном фоне (`IconRender` в тестах модов):

```bash
cd cbc-parts-assembly && xvfb-run -a ./gradlew runIconRender -PwithEnhancedShells   # ключ Create, автопушка, ракета
cd create-smart-logistics && xvfb-run -a ./gradlew runIconRender                    # умный кваквапорт
```

Пишет `mod-icons/<мод>.png` (1024×1024, для аватара проекта на CurseForge) и `src/main/resources/icon.png` каждого мода (512×512, `logoFile` в `neoforge.mods.toml`).
