# BloodSim application roadmap

[Русский](#ru) · [Results](../README.md) · [Raw data](../benchmarks)

## What runs today

The 2D local interface can recalculate a limited set of scenarios. The independent [3D Blood package](../experiments/cosmos) accepts named presets. Its offline viewers rotate, slice and replay saved data. Playback speed changes the display only. Python packages results and measures resource use. The Rust source is a comparison solver.

## Next milestone

A researcher should be able to change one parameter, run a new calculation and compare it with a saved baseline without editing source files. The first target is a configurable version of the 16-million-particle experiment, with a small preset for quick checks.

1. Choose a model and load a versioned scenario. Start with particle count, seed, box size, mesh, time interval, integration step and output cadence. Display units and validate supported combinations before allocation.
2. Estimate memory and disk needs from measured runs. Show uncertainty outside tested sizes. Let the user set limits and confirm the run.
3. Run the Blood engine locally. Show progress, elapsed time and mass balance. Save checkpoints with model version, integrator state and parameters. Verify that a resumed run matches an uninterrupted reference.
4. Save the scenario, compiler and code versions, hardware, logs, metrics and hashes together. Compare two runs at matching epochs using the same view and density scale.
5. Expose the same validated scenarios to the CLI and AI agents. Add optional local inference and bounded parameter sweeps after reproducible manual runs work.

The first acceptance test will reproduce a preset from a saved scenario, reject an invalid configuration, then change the seed and preserve both runs for comparison. GPU support, Linux ARM64 testing and local AI inference remain research goals.

## Replay

From the repository root with Blood 0.0.30 and Clang available, run a short check first. Python 3.9+ is used for measurement and hash verification.

```sh
cd experiments/cosmos
blood check
blood test --engine native
blood build --release -o cosmos
out=$(mktemp -d)
python3 measure.py prefix "$out/check"
```

The following separate workload runs the full 16-million-particle animation. Allow several GiB of local storage and about 22 minutes on the tested M5 Pro, plus packaging. Install NumPy for the HTML builder. Use the same shell and working directory.

```sh
./cosmos movie16 "$out/run"
python3 portable.py "$out/run"
echo "$out/run/Portable.html"
```

Open Portable.html locally. It embeds all 81 sampled steps and displays 40,000 particles. For a larger viewer with adjacent frame files, run `python3 movie.py "$out/run"`. For MP4 use `python3 movie_video.py "$out/run"` with OpenCV and ffmpeg with libx264. The generated checkpoints and large media stay outside Git. [Frame hashes](../benchmarks/movie16.json)

## RU

### От экспериментов к программе

Сейчас двумерная демонстрация поддерживает ограниченный набор параметров, трёхмерная модель — готовые сценарии. Просмотрщик поворачивает куб, показывает срезы и воспроизводит запись. Изменение скорости просмотра не пересчитывает физику.

Цель следующей версии — дать исследователю возможность изменить параметр, провести новый расчёт и сравнить его с исходным без редактирования кода. Начнём со сценария на 16 млн частиц и небольшого примера для быстрой проверки.

1. Выбор модели и загрузка сценария с версией формата. Ввод числа частиц, seed, размера куба, сетки, интервала, шага интегрирования и частоты записи. Проверка единиц и допустимых сочетаний до выделения памяти.
2. Оценка потребности в памяти и месте на диске по измерениям. Предупреждение о выходе за проверенный диапазон и возможность задать ограничения.
3. Локальный запуск ядра Blood с отображением прогресса, времени и баланса массы. Сохранение состояния интегратора и восстановление расчёта. Результат после возобновления сверим с непрерывным запуском.
4. Общий каталог для сценария, версий кода и компилятора, описания оборудования, журналов, метрик и контрольных сумм. Сравнение двух запусков в одинаковые эпохи с общим ракурсом и шкалой плотности.
5. Доступ к тем же сценариям из командной строки и через ИИ-агентов. Затем — серии запусков с ограничением ресурсов и подключение локальных моделей.

Критерий готовности первой версии — воспроизвести эталон из сохранённых параметров, отклонить ошибочную конфигурацию и сохранить отдельный результат после смены seed. Поддержка GPU, проверка Linux ARM64 и локальный ИИ остаются исследовательскими задачами.

[Команды сборки и запуска](#replay) · [Методика измерений и просмотр в 3D](../experiments/cosmos/SCALING.ru.md)
