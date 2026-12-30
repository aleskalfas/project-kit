"""The delegation setting: how much agents decide in a person's place (COR-072, COR-082).

The one home of the `delegation` block of the backbone configuration (ADR-057 point 2,
ADR-126). No other module reads the block:

- `setting` turns the block into values, or into the faults that make it read ask;
- `reading` reads it at the default branch's tip, with what lowers it for a run;
- `levels` says what it hands on, for named files and for a change;
- `signs` reads each sign of a change that holds or marks its merge: it names them, and
  `config_signs`, `agent_signs`, `permission_signs` and `project_signs` read them, over the
  two states `compared` holds, `narrowing` telling what merely narrows a permission;
- `raises` says whether one setting hands on more than another, and `check_diff` checks a
  change by it;
- `words` shows its words once in each clone, and keeps the mark that it did;
- `validation` judges the tree's setting for `pkit validate`;
- `move` plans the upgrade's move of a delegate's name into it;
- `commands` holds the `pkit delegation` commands.
"""
