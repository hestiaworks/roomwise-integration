# Roomwise

Room-by-room automations for Home Assistant, on one page of their own.

Roomwise runs the everyday automations of a house: lights that follow people,
stairs that light the way, bathroom fans, wall switches, curtains that open
slowly, and a handful of house jobs (an appliance finished, a stuck device
power-cycled, a sensor gone quiet). Each automation belongs to a room (a Home
Assistant area) or to the house as a whole. Every line it acts on can be opened
to see why it happened.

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

Only if you ticked the box when adding Roomwise: it then reads the automations
you already have and makes a Roomwise automation for each one it recognises.
Left unticked, Roomwise copies nothing, ever; you make each automation under
**New automation**. The importer knows a specific
set of blueprints, by their **file names** and their inputs; anything else is
left alone:

- motion lights made with the `motion_time_based_lights` blueprint (one named
  "Staircase Down Light" that has distance ranges comes in as a Staircase, its
  first sensor the bottom and its second the top);
- wall switches made with the `mqtt_multi_button_switch` blueprint;
- appliance notifications made with the `appliance_notify` blueprint;
- power-cycle recovery made with the `power_cycle_recovery` blueprint;
- a tariff sync, a sensor watchdog and a "do something after Home Assistant
  starts" automation, told by their shape;
- each room of the Gentle Cover integration becomes a Gentle curtains
  automation.

Every imported automation starts **switched off**, and your old automations
keep running untouched. With the box ticked Roomwise looks again at every
start, so an old automation added later comes in too (each one only once). Anything Roomwise does not recognise is left alone and
is not replaced; it keeps running until you turn it off yourself.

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

Roomwise never deletes your old automations, never deletes their helpers, and
never uninstalls Gentle Cover. When a curtain room moves over, Roomwise's
curtain takes over the old curtain's entity id, so dashboards, scenes and
voice assistants keep working; moving back gives the id back.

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
Switch off, turn the old one on.** Removing it gives the curtains' entity ids
back and deletes Roomwise's stored automations, but turns none of your old
automations back on.

## Recipes

**Automations → New automation** starts from a recipe. A recipe is a form: you
pick the sensors, lights and times, and Roomwise writes the steps.

| Recipe | What it does |
| --- | --- |
| Motion light | While a sensor sees someone, lights come on at a brightness for the time of day; off after nobody is seen for a while (60 s). A light turned off by hand stays off until the room is empty. |
| Staircase | Evening and night: the bottom or the top sensor turns the stair lights on; going down also lights a light below for a while (3 min). |
| Fan | By hand, or when the humidity rises (8 % within 10 min), the fan comes on; it goes off when the humidity is back near where it was (+5 %), or a while (15 min) after the light goes off — and at most after 60 min, whatever the rule. |
| Gentle curtains | Curtains open over 20 min in short moves, slow at first, and close over 10 min. |
| Wall switch | Each button of a switch toggles, turns on or off, or steps the brightness of lights. MQTT switches only (Zigbee2MQTT-style action topics). |
| Appliance finished | An appliance finishes: tell someone the time, energy and cost. |
| Power-cycle recovery | A device looks stuck: power-cycle its plug, at most 3 attempts. |
| Sensor watchdog | A sensor unavailable for 2 h: tell someone. |
| After Home Assistant starts | Home Assistant starts, wait 5 min, then do something. |
| Tariff sync | A tariff switches between night and day: selects are set to an option for each. |

The values in brackets are the defaults. House-wide values (when day, evening
and night start; the brightness for each; the brightness steps) live under
**Settings**, and an automation can override any of them.

## Steps and blocks

Every automation, recipe or not, is a list of steps on its **Steps** tab:
**WHEN** something happens, **IF** only while something is true, **THEN** do
something. Changing a step of a recipe automation makes it your own copy; the
recipe and the other automations made from it do not change.

Blocks are ready-made steps that remember things between runs:

- **Direction** — two sensors: which saw someone first, and how soon.
- **Humidity baseline** — remembers the humidity before a rise; done when it is
  back near it.
- **Clear the air** — a countdown that starts when a light goes off.
- **Presence light** — light by time of day, off when nobody is seen, and the
  turned-off-by-hand rule.
- **Stuck sensor**, **Appliance finished**, **Recovery** and **Countdown**.

**Brightness steps** is a THEN step: a light's next brightness step, up and
back down.

Roomwise turning a light off never counts as "by hand" for another Roomwise
automation, except a wall switch press: a person pressed it. Anything outside
Roomwise (the Home Assistant UI, a vendor app, the device itself) counts as by
hand. What an automation is holding, and its timers, survive a restart of Home
Assistant.

## The page

- **Now** — what is on, and why, room by room.
- **Automations** — every automation by room, with a switch for each; open one
  for its **Now**, **Settings** and **Steps** (and **Trips** for a staircase:
  each passage, its direction and time).
- **Activity** — what happened, day by day. Tap a line to see why: the sensor,
  the period, the setting that led to it.
- **Settings** — the house values every automation starts from. An
  automation's own **Settings** also hold its name, its room and Delete.

The page works at phone width.

## Known differences and limits in 0.1.0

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

On the page:

- The **Settings** tab of Motion light, Appliance finished, Power-cycle
  recovery, Sensor watchdog, After Home Assistant starts and Tariff sync uses a
  plain list of fields; those screens have no drawn layout yet.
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
