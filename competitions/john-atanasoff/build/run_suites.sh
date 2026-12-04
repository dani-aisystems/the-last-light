#!/bin/zsh
# Пуска наборите тестове на играта (само четене) и записва изхода в build/qa/. Ползва се за слайд 9 и за отчета.
cd "$(dirname "$0")/../../.." || exit 1
Q=competitions/john-atanasoff/build/qa
for t in story_test run_tests opening_test regress_test; do
  taskpolicy -b tools/godot --headless --path projects/games/last_light/godot -s res://tests/$t.gd > $Q/$t.out 2>&1
  echo "$t exit=$?" >> $Q/suites.log
done
tools/py -m pytest -q > $Q/pytest.out 2>&1; echo "pytest exit=$?" >> $Q/suites.log
echo DONE >> $Q/suites.log
