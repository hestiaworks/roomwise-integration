# Roomwise

Room-by-room automations for Home Assistant, on one page of their own.

Roomwise runs the everyday automations of a house: lights that follow people,
stairs that light the way, bathroom fans, wall switches, curtains that open
slowly, and a handful of house jobs (an appliance finished, a stuck device
power-cycled, a sensor gone quiet). Each automation belongs to a room (a Home
Assistant area) or to the house as a whole. Every line it acts on can be opened
to see why it happened.

Every automation is made from a recipe, and every recipe is a YAML file in your
Home Assistant config folder: change it on the page or in any editor, and the
automations made from it follow. Recipes can in turn use **blocks**, small
reusable pieces that are also files you can change.

### Recipes, automations and blocks

These three words come up all over the page, so here they are side by side:

- A **recipe** is a template: a form and the steps behind it. A recipe does
  nothing by itself.
- An **automation** is made from a recipe by filling in its form (which
  sensors, which lights). Automations are what run. Many automations can be
  made from one recipe.
- A **block** is a piece of a recipe or of another block, such as "turn these
  lights on, and off again after a while". A block does nothing by itself
  either; it runs inside the automations that use it.

So **Add to My recipes** copies a recipe to your recipe files; it does not
create an automation. To get an automation, use **New automation**, or
**Make an automation from it** after adding. Blocks work the same way: **Add to My blocks**
copies a Library block to **My blocks**, and recipes use it from there. A block from the
Library has to be added before a recipe's **+ Add a step** menu offers it.

It can take over from the automations you already have, one at a time, so the
old and the new never both act.

## Install

Roomwise is installed through [HACS](https://hacs.xyz) as a custom repository.
It needs Home Assistant 2025.6 or newer.

1. In HACS, open the menu ⋮ → **Custom repositories**.
2. Add `https://github.com/hestiaworks/roomwise-integration` with the type
   **Integration**.
3. Install **Roomwise**, then restart Home Assistant.
4. **Settings → Devices & services → Add integration → Roomwise.** It asks
   one thing: **Copy my existing automations and Gentle Cover rooms (switched
   off)**, off unless you tick it. The answer can't be changed later (remove
   and add Roomwise again to change it).

A **Roomwise** item appears in the sidebar (for administrators). Everything is
set up there.

## Copies of your old automations, switched off

**Automations → Import from Home Assistant** lists the automations you already
have, at any time, whatever you answered when adding Roomwise. Each row says
what it would become: a recipe automation, an automation with **its own
steps**, **already in Roomwise**, or **can't be read** and why (for example a
template condition, a delay between steps, or a blueprint Roomwise has no
recipe for). Tick the ones you want and import them. **Not imported yet** hides
the ones already in Roomwise; **All** shows them too.

If you ticked the box when adding Roomwise, it also does this by itself at
every start, for every automation it can read (each one only once).

Roomwise recognises a specific set of blueprints, by their **file names** and
their inputs, and makes a recipe automation of each:

- motion lights made with the `motion_time_based_lights` blueprint (one named
  "Staircase Down Light" that has distance ranges comes in as a Staircase, its
  first sensor the bottom and its second the top);
- wall switches made with the `mqtt_multi_button_switch` blueprint;
- appliance notifications made with the `appliance_notify` blueprint;
- power-cycle recovery made with the `power_cycle_recovery` blueprint;
- a tariff sync, a sensor watchdog and a "do something after Home Assistant
  starts" automation, told by their shape;
- each room of the Gentle Cover integration becomes a Gentle curtains
  automation;
- each appliance of the Appliance Cycle integration becomes an Appliance
  finished automation, or fills in the one that already reads its sensor.

Any other automation whose triggers, conditions and actions Roomwise can read
comes in with its own steps. One it can't read is left alone and is not
replaced; it keeps running until you turn it off yourself.

Every imported automation starts **switched off**, and your old automations
keep running untouched. Roomwise never writes to `automations.yaml`.

Each old automation becomes one Roomwise automation of its own. Two old
automations that did one job between them (for example, one per wall switch in
the same room) come in as two, not one.

## Moving over, one at a time

Open an automation and switch it on. Roomwise asks first and names the old
automation it replaces:

- **Switch on, turn the old one off** — the old one is turned off in the same
  step, so the two never run together. If the old one cannot be turned off,
  Roomwise stays off.
- If you turn the old one back on later while Roomwise's is on, Roomwise's
  pauses.

To move back, switch the Roomwise automation off and choose:

- **Switch off, turn the old one on** — the old one takes over again in the
  same step; or
- **Switch off, leave the old one off.**

Roomwise never deletes your old automations and never uninstalls Gentle Cover
or Appliance Cycle. A helper you made by hand is deleted only when you ask,
one at a time (see **No longer used** below). When a curtain room or an
appliance moves over, Roomwise's entity takes over the old entity's id, so
dashboards, scenes and voice assistants keep working; moving back gives the id
back. An old entity defined in YAML (not in the entity registry) can't be
renamed: Roomwise asks you to remove it from your YAML first.

An automation is deleted from the foot of its **Settings** (**Delete
automation**). Deleting switches it off but turns nothing back on: **the old
automation it replaces stays as it is**, and deleting a Gentle curtains
automation does not switch the old Gentle Cover rooms back on. Move back first
(switch it off with **Switch off, turn the old one on**), or turn the old one on
by hand afterwards (Gentle Cover rooms under Settings → Devices & services →
Gentle Cover). **Delete, import the old one again** makes a fresh, switched-off
copy of the old automation it came from (only when copies were chosen on adding
Roomwise; otherwise it just deletes).

**Before removing the Roomwise integration, switch each automation off with
Switch off, turn the old one on.** Removing it gives back the entity ids it
took over and deletes Roomwise's stored automations, but turns none of your old
automations back on.

## Recipes

**Automations → New automation** starts from a recipe. A recipe is a form: you
pick the sensors, lights and times, and Roomwise writes the steps. These ten
come with Roomwise:

| Recipe | What it does |
| --- | --- |
| Motion light | While a sensor sees someone, lights come on at a brightness for the time of day; off after nobody is seen for a while (60 s). A light turned off by hand stays off until the room is empty. |
| Staircase | Day, evening and night, each with its own lights and its own level for every light (or off): the bottom or the top sensor turns the stair lights on; going down also lights a light below for a while (3 min). With distance sensors, each end counts someone only when they are close (the top within 1.5 m). |
| Fan | By hand, or when the humidity rises (8 % within 10 min), the fan comes on; it goes off when the humidity is back near where it was (+5 %), or a while (15 min) after the light goes off — and at most after 60 min, whatever the rule. |
| Gentle curtains | Curtains open over 20 min in short moves, slow at first, and close over 10 min. |
| Wall switch | Each button of a switch toggles, turns on or off, or steps the brightness of lights. MQTT switches only (Zigbee2MQTT-style action topics). |
| Appliance finished | Watches an appliance's plug: running above a power for a while (10 W for 2 min), finished below one (5 W for 10 min). Tells someone when it starts and finishes, with the time, energy and cost. |
| Power-cycle recovery | A device looks stuck: power-cycle its plug, at most 3 attempts. |
| Sensor watchdog | A sensor unavailable for 2 h: tell someone. |
| After Home Assistant starts | Home Assistant starts, wait 5 min, then do something. |
| Tariff sync | A tariff switches between night and day: selects are set to an option for each. |

The values in brackets are the defaults. House-wide values (when day, evening
and night start; the brightness for each; the brightness steps) live under
**Settings**, and an automation can override any of them.

### My recipes and the Library

**Automations → Recipes** has two lists:

- **Library** — the recipes that come with Roomwise. They aren't changed in
  place: changing one adds your copy to My recipes first.
- **My recipes** — your copies, one file each, in
  `<config>/roomwise/recipes/` (for example `/config/roomwise/recipes/staircase.yaml`).
  **Add to My recipes** copies a Library recipe here, and **Make an automation
  from it** then opens its form; picking a Library recipe under **New
  automation** adds it first. **+ New recipe** starts one from scratch, or from
  an automation's own steps. **Remove** deletes a recipe's file after asking; a
  recipe an automation is made from can't be removed until those automations
  are deleted or changed. A removed Library recipe can be added again.

Every automation is made from a recipe in My recipes, and all of them can be
changed. When a recipe changes, every automation made from it follows: values
you set are kept where they still fit, a value that no longer fits goes back to
its default (Roomwise says which before you save), and a new setting starts at
its default. A step the edit removes lets go of what it was holding and turns
nothing off. Removing the power-cycle step of a Power-cycle recovery is refused
while it is in the middle of a power cycle; save again when it has finished.

When a newer version of a Library recipe comes with an update of Roomwise, its
copy in My recipes shows **Update available**. Open it to see what changed and
choose **Keep mine** or **Take it**. **Take it** replaces your copy with the
Library's whole; a setting you added that it doesn't have is listed first as
one that would be lost.

### Changing a recipe on the page

Open a recipe for its four tabs:

- **Settings** — the settings its form asks for, in sections: label, kind,
  default (a number, or a house setting), help line, optional or not. Drag to
  reorder or move between sections; **+ Add a setting**, **+ Add a section**,
  **Preview the form**.
- **Steps** — the steps in words. A dashed chip is a setting; click a chip to
  pick another setting of the same kind or a fixed value. Add, move and remove
  steps.
- **Words** — the sentences that describe an automation on its card and in
  lists, with the settings in braces.
- **File** — the YAML itself, in an editor that checks it as you type: a
  problem shows on its line with a suggestion, and completion offers the keys,
  kinds and settings that fit where you are. **Save** stays off while the text
  has a problem.

On an automation's **Steps**, a fixed value can be turned into a setting with
**Make it a setting**: either for this automation only (it becomes your own
copy), or in the recipe, where this automation keeps the value and the others
get the default.

### Editing the files yourself

The files in `<config>/roomwise/recipes/` can be edited in any editor (the File
editor or Studio Code Server add-on, or over a network share). Roomwise looks at them every 30
seconds. A file with a mistake, a missing file, or one that is half saved never
stops or changes a running automation: the last good version keeps running,
and **Problems** names the file and the line until it is fixed.

## Blocks

A block is a piece of automation with its own settings, that a recipe (or
another block) uses as one of its steps. **Automations → Blocks** has two
lists, like Recipes:

- **Library** — the blocks that come with Roomwise. **Add to My blocks** copies
  one.
- **My blocks** — your copies, one file each, in `<config>/roomwise/blocks/`
  (for example `/config/roomwise/blocks/light_for_a_while.yaml`). **+ New
  block** starts one from scratch. **Remove** deletes a block's file after
  asking; a block a recipe, another block or an automation's own steps use
  can't be removed until those are changed. A block's **Settings** and
  **States** tabs show what the file says; to change it, use **Edit in the file**
  (or the **+ Add …** buttons, which write the line for you).

A block is built one of two ways:

- **From steps** — a short list of things to do, in order: *if*, *then*,
  *use another block*, and *give* an outcome (a name the recipe can branch on,
  such as `done`). **Lights for a while** is one: it turns its lights on and
  off again after the time you set, and gives `done`.
- **As states** — a small state machine for something that goes through
  stages, remembering where it is and what it noted along the way, even across
  a restart of Home Assistant. **Appliance cycle (states)** is one: it moves
  between idle, running and finished as a plug's power rises and falls, gives
  `started` and `finished`, and keeps when each happened. A state can change
  when a sensor changes or crosses a value (optionally for some time), or
  after it has lasted a while.

A block file, in brief:

```yaml
block: light_for_a_while
name: Lights for a while
kind: steps               # steps | states
inputs:                   # the block's own settings
  lights: {type: lights, label: Lights}
  for_s:  {type: seconds, default: 60, label: Off after}
outputs: [done]           # what it can give back
steps:
  - {id: "on",  then: {light_on: $lights}, holds: true}
  - {id: "off", then: {light_off: $lights, after: $for_s}, holds: true}
  - {id: done, give: done}
```

A recipe uses it as a step: `{id: hall, block: light_for_a_while, with:
{lights: $lights}, branches: {done: [...]}}`. A states block has `remember:`,
`start:` and `states:` in place of `steps:`; open **Appliance cycle (states)**
in the Library to see one in full.

The File tab of a block checks it as you type, the same way as a recipe's.
Everything about a recipe's or a block's words lives in its own file, under
`words:`.

**Changing a block changes what uses it.** Save, and Roomwise says which
recipes and automations use the block and what will happen to them (for
example, an automation whose state machine loses its current state starts
again at its first state, and that is said before you confirm). Their steps,
sentences and running timers follow the new file.

**A broken block file.** If a block file has a mistake, is half saved, or has
been deleted while recipes use it, the last good version keeps running, the
recipes and automations using it don't change, and **Problems** names the file
and the line. Save stays off on the page until the text is right. A recipe
that was read before its block existed loads as soon as the block does.

When a newer version of a Library block comes with an update of Roomwise, your
copy shows **Update available**, with what changed, and you decide.

## Steps and built-in blocks

Every automation, recipe or not, is a list of steps on its **Steps** tab:
**WHEN** something happens, **IF** only while something is true, **THEN** do
something. Changing a step of a recipe automation makes **that automation's
steps its own**; the recipe and the other automations made from it do not
change. Before the first change the Steps tab says so in one line. After it,
the automation shows "Own steps · made from <recipe>. Changes to the recipe
don't reach it." with two actions:

- **Follow <recipe> again** puts the recipe link back with the settings the
  automation had when it took its own steps (kept for exactly this). Its own
  steps are dropped; you are asked first. One that took its own steps before
  0.3.3 has no kept settings: the recipe's form opens with what its steps still
  say (the lights by time of day included); anything they no longer say is named
  and Save waits until you fill it in.
- **Save as a new recipe** opens the new-recipe form on My recipes, filled with
  this automation. The automation keeps its own steps; it does not follow the
  new recipe.

To change **one** automation (say, another motion sensor in its WHEN), use its
Steps tab: **+ sensor** on a WHEN adds a trigger. To change **every**
automation that follows a recipe, edit the recipe under My recipes. "Used by"
on My recipes lists only the automations that follow it; ones made from it
with their own steps are named apart, and never stop you removing it.

Every automation also has a **YAML** tab. A recipe automation shows its recipe
and its settings (the same as its Settings tab); *show the steps here* adds
the rows the recipe builds, and saving changed steps makes them its own, as
above. An automation with its own steps shows its steps. Entity ids are
written as they are. Saving is checked on the server first: a mistake comes
back with its line and nothing is saved. MAKES steps (the helpers an
automation makes in Home Assistant) are shown but can't be changed, added or
removed there.

The step editor only offers what runs: "sees someone within a distance" is
offered for motion, occupancy and presence sensors, and the distance limit
comes with its distance sensor (device class distance, or a length unit).
Saving or loading a step that has a limit and no distance sensor, or that
"sees someone" on another kind of sensor, is refused. A step stored before
that rule shows a problem line (and is listed in Problems); nothing is repaired.

Roomwise also has some built-in blocks, ready-made steps that remember things between runs. They are chosen on the Steps tab and aren't files:

- **Direction** — two sensors: which saw someone first, and how soon.
- **Humidity baseline** — remembers the humidity before a rise; done when it is
  back near it.
- **Clear the air** — a countdown that starts when a light goes off.
- **Presence light** — light by time of day, off when nobody is seen, and the
  turned-off-by-hand rule.
- **Stuck sensor**, **Appliance finished**, **Recovery** and **Countdown**.

**Dim one step** is a THEN step: a light's next double-click step, up and
back down.

Roomwise turning a light off never counts as "by hand" for another Roomwise
automation, except a wall switch press: a person pressed it. Anything outside
Roomwise (the Home Assistant UI, a vendor app, the device itself) counts as by
hand. What an automation is holding, and its timers, survive a restart of Home
Assistant.

## Made for Home Assistant

Some recipes make entities that the rest of Home Assistant can use, in
dashboards, other automations or the energy view. They are listed on the
automation's **Settings** under **Made for Home Assistant**, and all together
under **Settings → Made by Roomwise**:

| Recipe | Makes |
| --- | --- |
| Appliance finished | `sensor.<name>_cycle`: idle, running, paused or finished, with when it started and finished, its energy and cost. Optionally one monthly energy sensor (kWh) per tariff zone. |
| Power-cycle recovery | `sensor.<device>_recovery`: watching, cycling or gave up. |
| Sensor watchdog | Optionally `binary_sensor.sensors_silent`: on while a watched sensor is unavailable. |

Each automation's entities sit under one device named after the automation,
in its room. Renaming the automation renames the device but never an entity
id; an entity id changes only when you change it there, and Roomwise asks
first. While the automation is off its entities are unavailable. Deleting the
automation removes them, after Roomwise asks and shows where they are used.

### Appliances, and moving from Appliance Cycle

An Appliance finished automation detects the cycle itself from the plug's
power: running above 10 W for 2 min, finished below 5 W for 10 min (washers and
dryers pause 6–7 min mid-cycle), "finished" shown for 60 min, and a restart
within 5 min of finishing ignored (opening the door doesn't start a new cycle).
All of these are settings. If the plug goes unavailable or unknown mid-cycle,
the cycle is paused (its sensor says `paused`) and the gap is not in its
duration; back within 30 min it carries on, gone longer it ends without a
"finished" notice and Activity says when the plug went offline. With an energy
counter it adds up kWh and cost per cycle, at the price of the moment each kWh
was used.

If you use the Appliance Cycle integration, each of its appliances is offered
under **Import from Home Assistant** (and imported by itself if you ticked the
box when adding Roomwise), switched off. Switching the Roomwise automation on turns the Appliance Cycle
entry off, takes over its sensor's entity id with the same states and
attributes, and picks up a cycle that is running at that moment. Switching it
off with **turn the old one on** gives everything back.

## Electricity tariff

**Settings → Electricity tariff** describes your tariff once, for the whole
house: any number of zones, each with a name, a price (a number, or a sensor
that holds the price) and its hours: every day, or weekdays and weekends apart,
and one zone can be "the rest of the time". Zones that overlap or leave a gap
are refused, with the hours named.

Switched on, it keeps three entities:

- `sensor.electricity_tariff` — the zone now;
- `sensor.electricity_price` — the price now;
- `binary_sensor.night_tariff` — with two zones: on in the zone named "night",
  otherwise in the cheaper one.

Utility meters' tariff selects you list under it follow the zone. Appliance
automations read the price from it unless they have their own price sensor.
Switching it on turns off what it replaces (an old tariff automation, and any
Roomwise Tariff sync driving the same meters) and can take over the old price
sensor's entity id.

## Settings → Roomwise

How Roomwise behaves for every automation:

- **Pause all automations** — nothing new happens until you switch it back;
  lights and fans stay as they are. Wall switch automations keep working, so a
  press still does what it should. Your old automations are not turned on.
- **After a restart, catch up on what was missed** (30 min) — a light due off
  10 min ago goes off now; one due longer ago than this is left as it is and
  shows in Activity.
- **A sensor counts as gone after** (10 min) — a motion or presence sensor
  that drops out keeps its last reading this long. 0: gone at once.
- **Keep Activity for** (14 days).
- **Notices go to, unless an automation says otherwise** (Home Assistant's
  notifications).

`binary_sensor.roomwise_problems` is on while the **Problems** list has
anything in it; its attributes give the count, the automations and since when.
Use it to be told when something needs a look.

## No longer used

**Settings → No longer used** lists the helpers you made by hand for your old
automations (toggles, counters, numbers, date/times and timers) once nothing
reads them any more, with where they were used. Helpers Roomwise made that no
automation makes any more (a recipe file edited by hand dropped them) are listed
there too. Each can be deleted with its
own confirm, one at a time. Roomwise finds uses by searching your YAML and
dashboards as text, so a helper named only in a comment still counts as used;
a used helper is never offered for deletion.

## The page

- **Now** — what is on, and why, room by room.
- **Automations** — every automation by room, with a switch for each; open one
  for its **Now**, **Settings** and **Steps** (and **Trips** for a staircase:
  each passage, its direction and time). **Import from Home Assistant**,
  **Recipes** and **Blocks** open from here.
- **Activity** — what happened, day by day. Tap a line to see why: the sensor,
  the period, the setting that led to it.
- **Settings** — the house values every automation starts from, the
  electricity tariff, what Roomwise makes, helpers no longer used, and how
  Roomwise behaves. An automation's own **Settings** also hold its name, its
  room and Delete.

The page works at phone width.

## What's new in 0.3.3

- One automation changed alone: its steps become its own (the recipe and the
  others are untouched), it says so, and it can follow the recipe again.
- A YAML tab on every automation.
- A step editor that only offers what runs: a distance limit needs a distance
  sensor, "sees someone" needs a sensor that can; steps stored wrongly before
  show a problem line.
- Fixed: a recipe's by-time light rule is kept when its steps are saved from the page.
- A bad stored step ("Within 1.5 m" with no distance sensor) has a one-click
  "Remove the distance limit", doesn't block changes to the automation's other
  steps, and is listed on Problems even while the automation is off.
- The YAML tab reads `on`, `off` and `23:00` as you typed them, keeps a setting
  you leave out, shows an automation's own overrides, refuses to rename the
  block a helper reads, and refuses a save made from text that is out of date.
- An automation with its own steps keeps its Trips tab if it is a staircase.

## What's new in 0.3.2

- **A distance limit works with mmWave sensors that report 0 when nobody is
  there.** A distance of 0 now means nobody is seen, not "0 m away". When
  presence turns on while the distance still reads 0, nothing happens yet; the
  first reading that comes within your limit while presence is on counts as
  someone arriving. This applies to the Staircase (bottom and top sensors),
  Motion light's "Counts within" and its distance ranges. A distance sensor
  that is unavailable still never blocks presence. In Settings a sensor
  reading 0 shows "now nobody".

## What's new in 0.3.1

- **Tariff zone times are picked, not typed.** Each zone's times are a list of
  ranges with a From and a To time picker (Home Assistant's own time input when
  the page can load it, so your 24-hour setting applies; if not, your browser's
  own time picker). "next day" shows when To is earlier than From;
  From and To can't be the same; a range that overlaps another zone is flagged
  on its row. **+ another time range** adds one, ✕ removes one. Zones you
  already have open as they were.
- **Tariff sync steps aside.** While the Electricity tariff setting is on,
  Tariff sync is not offered in the Library or in New automation. A Tariff
  sync automation you already have stays; if every select it sets is one of the
  tariff's meters it says "Replaced by Electricity tariff — delete it when you
  like", otherwise it just keeps running. Roomwise deletes nothing. With the
  setting off, everything is as before.

## What's new in 0.3.0

- **Blocks.** Reusable pieces, built from steps or as states, in **My blocks**
  (`<config>/roomwise/blocks/`) and a **Library** with two to start from: Lights
  for a while and Appliance cycle (states). Recipes use them as steps; editing a
  block updates everything that uses it, after asking.
- **Staircase lights by time of day.** Each light has its own setting for Day,
  Evening and Night: off, on, or a brightness for each dimmable light. Day is
  new: the stairs can light in the daytime too.
- **Recipe words live in the files.** The sentences of every recipe, including
  the ten that come with Roomwise, are in each recipe's `words:` and can be
  changed there.
- Making an automation from a recipe works again after a reload of the page,
  tariff zones keep their identity when renamed or reordered, and a recipe or
  block file that failed to read is read again once it is fixed.

## What's new in 0.2.1

- **Remove** on each row of My recipes (asked first; never a recipe in use).
- The Library says what adding does, and offers **Make an automation from it**
  after adding. **+ New recipe** explains **Starts from**.
- Renaming a tariff zone no longer asks whether to delete it.
- A save question goes away when you change what you were saving.
- Deleting a helper under **No longer used** gives back the entity id it took
  over.
- **Make it a setting** keeps a hand edit of the recipe file that is waiting
  to be taken.
- A recipe file Roomwise can't take is listed under Problems once, instead of
  failing every 30 s.

## Upgrading from 0.2

- Your automations don't change. Stored data gains two small lists (cached
  blocks and dismissed block updates) and each tariff zone gets an id; going
  back to 0.2 after upgrading is not supported.
- Your copy of **Staircase** shows **Update available**. Taking it keeps every light and
  level you had and sets Day to off ("—"), so the stairs behave as before until
  you choose a Day setting. Until you take it, the 0.2 copy keeps running.
- Your copies of the recipes that come with Roomwise take the sentences from the
  Library's files, once. Sentences that can't be read never stop an
  automation's steps; they show under Problems with their line.
- A new folder, `<config>/roomwise/blocks/`, appears when you add a block.

## Upgrading from 0.1

- At the first start of 0.2, every recipe your automations use is copied to
  `<config>/roomwise/recipes/`. Your automations don't change.
- The staircase's top sensor now counts only within 1.5 m, like the bottom one,
  so someone walking past upstairs doesn't light the stairs. It needs the top
  sensor's distance sensor, filled in by itself when the sensor's device has
  exactly one; otherwise pick it in the staircase's **Settings**.
- A presence sensor that drops out now keeps its last reading for 10 min. Set
  **A sensor counts as gone after** to 0 for 0.1's behaviour.
- Entities your automations make sit under one device per automation.
- An automation from 0.1 that had no one to notify still notifies no one; a
  new one left empty uses **Notices go to** from Settings → Roomwise.
- An Appliance finished automation from 0.1 that reads an Appliance Cycle
  sensor gets that appliance's plug and cycle settings. It also gets a
  `sensor.<name>_cycle` entity of its own, unavailable until you switch the
  automation off and on again to take over from Appliance Cycle.
- Going back to 0.1 after upgrading is not supported.

## Known differences and limits in 0.2.0

Where Roomwise behaves differently from the automations it replaces:

- **Brightness steps going up:** a light below the lowest step goes to the
  lowest step. The old wall-switch blueprint went to medium brightness.
- **A night that starts after midnight:** until then it is still evening. The
  old blueprint already called that time night.
- **A staircase seen at one end only:** the stairs turn off 20 s after the
  30 s passage window ends, so 50 s after the first sensor. The stairs never go
  off before a passage could complete.
- **Automations it does not recognise** are not imported or replaced. Turn
  them off by hand when a Roomwise automation does their job.
- **One Roomwise automation per old automation:** old automations that shared a
  job (for example, the switches on both sides of a door) are not merged.

Recipes and helpers:

- Recipe files keep the setting names of 0.1 (`window_s`, `max_m`,
  `down_for_s`, in seconds), because stored automations depend on them.
- Recipes can't yet be shared as a file or a link.
- Entities an automation makes are sensors and binary sensors only.
- An Appliance Cycle appliance imported into an automation that is already on
  keeps reading the old sensor until you switch the automation off and on
  again; that switch-on is the takeover.

On the page:

- On **Steps**, a WHEN, IF or THEN keyword opens what kind of step it is: WHEN
  something turns on or off, a time of day, or Home Assistant starting; IF a
  time of day, something on or off, or a value above or below; THEN lights on or
  off, turn on, turn off, toggle, tell someone, or open or close curtains
  gently. Humidity rises, button presses and the other kinds the recipes make
  are kept and shown but can't be picked there: a wall switch's buttons are set
  in the Wall switch recipe.

## Development

```sh
python3 -m venv .venv && .venv/bin/pip install -r requirements-test.txt
.venv/bin/python -m pytest -q
python3 tools/check_kits.py
```

## License

See [LICENSE](LICENSE).
