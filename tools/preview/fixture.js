// A stand-in Home Assistant for tools/preview/preview.mjs. The data below is written by
// tools/preview/make_fixture.py with view.py from a made-up house; do not edit it by hand.
// window.PREVIEW_PROBLEMS = "None" leaves the problems out.
window.RW_FIXTURE = {
 "data": {
  "period_word": "Night · until 07:58",
  "problems": [
   {
    "key": "silent:bath_fan:sensor.bath_humidity",
    "severity": "warning",
    "title": "Bathroom Temp Sensor silent for 3 h 10 min",
    "detail": "Until it reports again, Bath fan stops only at its 60 min limit. Press the sensor’s button if it stays silent.",
    "automation_id": "bath_fan",
    "automation": "Bath fan",
    "since": "2026-12-10T20:00:00+00:00"
   }
  ],
  "now_rows": [
   {
    "id": "staircase_lights",
    "name": "Staircase lights",
    "room": "Staircase",
    "state": "Going down · Kitchen LED 40 % until 01:12",
    "dot": "down"
   },
   {
    "id": "bath_fan",
    "name": "Bath fan",
    "room": "Bathroom",
    "state": "On 18 min · 66 %, started at 51 % · off at ≤ 56 % or 01:52",
    "dot": "on"
   },
   {
    "id": "toilet_fan",
    "name": "Toilet fan",
    "room": "Toilet",
    "state": "Clearing the air · light off 01:04 · 9 min left",
    "dot": "on"
   },
   {
    "id": "wardrobe_light",
    "name": "Wardrobe light",
    "room": "Wardrobe",
    "state": "Left off by hand · back once empty for 60 s",
    "dot": "warn"
   }
  ],
  "nothing_line": "",
  "today": [
   {
    "t": "01:09",
    "what": "Staircase · going down (5.5 s, 2.4 m)",
    "why": "Stairs 10 %, Kitchen LED 40 % for 3 min",
    "src": "Staircase",
    "sentence": "",
    "chain": []
   },
   {
    "t": "01:04",
    "what": "Toilet LED turned off by hand",
    "why": "Toilet fan clears the air · off at 01:19",
    "src": "Toilet",
    "sentence": "",
    "chain": []
   },
   {
    "t": "00:58",
    "what": "Wardrobe LED turned off by hand",
    "why": "Left off until the wardrobe is empty for 60 s",
    "src": "Wardrobe",
    "sentence": "",
    "chain": []
   },
   {
    "t": "00:52",
    "what": "Bath fan on · humidity 51 → 63 % in 6 min",
    "why": "51 % remembered · off at ≤ 56 % or 01:52",
    "src": "Bathroom",
    "sentence": "",
    "chain": []
   }
  ],
  "today_line": "4 of 7 today",
  "areas": [
   {
    "room": "Staircase",
    "state": "going down · 01:09 · night",
    "cards": [
     {
      "id": "staircase_lights",
      "name": "Staircase lights",
      "recipe": "Staircase",
      "recipe_id": "staircase",
      "on": true,
      "old": "",
      "line": [
       {
        "text": "Evening and night: stairs + handrail on · going down also ",
        "cls": ""
       },
       {
        "text": "Kitchen LED",
        "cls": "k"
       },
       {
        "text": " for ",
        "cls": ""
       },
       {
        "text": "3 min",
        "cls": "k"
       }
      ],
      "running": true,
      "held": false,
      "live": "↓ Going down · 5.5 s · 2.4 m",
      "live_sub": "Stairs 10 % · Kitchen LED 40 % until 01:12 · today 1 up, 1 down",
      "live_cls": "down",
      "spark": "",
      "map": [],
      "quick": [
       {
        "field": "evening_pct",
        "label": "Stairs evening",
        "val": "30",
        "unit": "%",
        "step": 5,
        "scale": 1
       },
       {
        "field": "night_pct",
        "label": "night",
        "val": "10",
        "unit": "%",
        "step": 5,
        "scale": 1
       },
       {
        "field": "down_night_pct",
        "label": "Kitchen LED night",
        "val": "40",
        "unit": "%",
        "step": 5,
        "scale": 1
       },
       {
        "field": "window_s",
        "label": "Other sensor within",
        "val": "30",
        "unit": "s",
        "step": 5,
        "scale": 1
       }
      ],
      "short": "↓ Going down · until 01:12",
      "spark_aria": "",
      "foot": "Last ran 01:09 · 2 times today"
     },
     {
      "id": "staircase_down_switch",
      "name": "Staircase Down Switch",
      "recipe": "Wall switch",
      "recipe_id": "wall_switch",
      "on": true,
      "old": "",
      "line": [
       {
        "text": "3 buttons",
        "cls": "k"
       },
       {
        "text": " · Kitchen LED, Staircase LED, Kitchen LED, Kitchen Sink LED off",
        "cls": ""
       }
      ],
      "running": false,
      "held": false,
      "live": "Last press 00:31",
      "live_sub": "Bottom right, single → Staircase LED off",
      "live_cls": "",
      "spark": "",
      "map": [
       {
        "pos": "Top left",
        "act": "Kitchen LED, Kitchen Sink LED off"
       },
       {
        "pos": "Bottom left",
        "act": "Kitchen LED · double: brightness"
       },
       {
        "pos": "Bottom right",
        "act": "Staircase LED · double: brightness"
       }
      ],
      "quick": [],
      "short": "Last press 00:31",
      "spark_aria": "",
      "foot": "Last ran 00:31 · 1 press today"
     }
    ]
   },
   {
    "room": "Bathroom",
    "state": "fan on · humidity 66 %",
    "cards": [
     {
      "id": "bath_fan",
      "name": "Bath fan",
      "recipe": "Fan",
      "recipe_id": "fan",
      "on": true,
      "old": "",
      "line": [
       {
        "text": "By hand, or humidity rises ",
        "cls": ""
       },
       {
        "text": "8 %",
        "cls": "k"
       },
       {
        "text": " in ",
        "cls": ""
       },
       {
        "text": "10 min",
        "cls": "k"
       },
       {
        "text": " → fan on · off at ",
        "cls": ""
       },
       {
        "text": "+5 %",
        "cls": "k"
       },
       {
        "text": ", or ",
        "cls": ""
       },
       {
        "text": "15 min",
        "cls": "k"
       },
       {
        "text": " after the light goes off",
        "cls": ""
       }
      ],
      "running": true,
      "held": false,
      "live": "66 % → off at ≤ 56 % or 01:52",
      "live_sub": "On 18 min · 51 % before the bath",
      "live_cls": "",
      "spark": "0,80 31.4,77.2 42.9,68.8 51.4,46.4 65.7,1.6 82.9,21.2 97.1,38 100,38",
      "map": [],
      "quick": [
       {
        "field": "margin",
        "label": "Margin",
        "val": "5",
        "unit": "%",
        "step": 1,
        "scale": 1
       },
       {
        "field": "after_s",
        "label": "After the light goes off",
        "val": "15",
        "unit": "min",
        "step": 1,
        "scale": 60
       },
       {
        "field": "max_s",
        "label": "At most",
        "val": "60",
        "unit": "min",
        "step": 5,
        "scale": 60
       }
      ],
      "short": "66 % → off at ≤ 56 % or 01:52",
      "spark_aria": "Humidity: 51 % before, up to 79 %, now 66 %",
      "foot": "Last ran 00:52"
     },
     {
      "id": "bathroom_switches",
      "name": "Bathroom switches",
      "recipe": "Wall switch",
      "recipe_id": "wall_switch",
      "on": true,
      "old": "",
      "line": [
       {
        "text": "3 buttons",
        "cls": "k"
       },
       {
        "text": " · Bathroom Ceiling Light, Bathroom LED, Mirror LED, Bathroom fan",
        "cls": ""
       }
      ],
      "running": false,
      "held": false,
      "live": "Last press 00:50",
      "live_sub": "Bottom, single → Bathroom LED 10 %, Mirror LED off",
      "live_cls": "",
      "spark": "",
      "map": [
       {
        "pos": "Top",
        "act": "Bathroom Ceiling Light"
       },
       {
        "pos": "Bottom",
        "act": "Bathroom LED, Mirror LED · double: brightness"
       },
       {
        "pos": "Right",
        "act": "Bathroom fan"
       }
      ],
      "quick": [],
      "short": "Last press 00:50",
      "spark_aria": "",
      "foot": "Last ran 00:50"
     }
    ]
   },
   {
    "room": "Toilet",
    "state": "clearing the air · fan off at 01:19",
    "cards": [
     {
      "id": "toilet_fan",
      "name": "Toilet fan",
      "recipe": "Fan",
      "recipe_id": "fan",
      "on": true,
      "old": "",
      "line": [
       {
        "text": "By hand → off ",
        "cls": ""
       },
       {
        "text": "15 min",
        "cls": "k"
       },
       {
        "text": " after the light goes off · at most ",
        "cls": ""
       },
       {
        "text": "60 min",
        "cls": "k"
       }
      ],
      "running": true,
      "held": false,
      "live": "Clearing the air · 9 min left",
      "live_sub": "Light off 01:04 · fan off at 01:19",
      "live_cls": "",
      "spark": "",
      "map": [],
      "quick": [
       {
        "field": "after_s",
        "label": "After the light goes off",
        "val": "15",
        "unit": "min",
        "step": 1,
        "scale": 60
       },
       {
        "field": "max_s",
        "label": "At most",
        "val": "60",
        "unit": "min",
        "step": 5,
        "scale": 60
       }
      ],
      "short": "Clearing the air · 9 min left",
      "spark_aria": "",
      "foot": "Last ran 01:04"
     },
     {
      "id": "toilet_light",
      "name": "Toilet light",
      "recipe": "Motion light",
      "recipe_id": "motion_light",
      "on": true,
      "old": "",
      "line": [
       {
        "text": "Someone seen → Toilet LED by time of day · off after ",
        "cls": ""
       },
       {
        "text": "60 s",
        "cls": "k"
       },
       {
        "text": " empty",
        "cls": ""
       }
      ],
      "running": false,
      "held": false,
      "live": "Off",
      "live_sub": "",
      "live_cls": "",
      "spark": "",
      "map": [],
      "quick": [
       {
        "field": "brightness.day",
        "label": "Day",
        "val": "70",
        "unit": "%",
        "step": 5,
        "scale": 1
       },
       {
        "field": "brightness.evening",
        "label": "evening",
        "val": "30",
        "unit": "%",
        "step": 5,
        "scale": 1
       },
       {
        "field": "brightness.night",
        "label": "night",
        "val": "10",
        "unit": "%",
        "step": 5,
        "scale": 1
       }
      ],
      "short": "Last ran 00:55",
      "spark_aria": "",
      "foot": "Last ran 00:55"
     }
    ]
   },
   {
    "room": "Hallway",
    "state": "lit 10 % · someone seen 2 min ago",
    "cards": [
     {
      "id": "hallway_light",
      "name": "Hallway light",
      "recipe": "Motion light",
      "recipe_id": "motion_light",
      "on": true,
      "old": "",
      "line": [
       {
        "text": "Someone seen → Hallway LED by time of day · off after ",
        "cls": ""
       },
       {
        "text": "60 s",
        "cls": "k"
       },
       {
        "text": " empty",
        "cls": ""
       }
      ],
      "running": true,
      "held": false,
      "live": "On · 10 %",
      "live_sub": "",
      "live_cls": "",
      "spark": "",
      "map": [],
      "quick": [
       {
        "field": "brightness.day",
        "label": "Day",
        "val": "70",
        "unit": "%",
        "step": 5,
        "scale": 1
       },
       {
        "field": "brightness.evening",
        "label": "evening",
        "val": "30",
        "unit": "%",
        "step": 5,
        "scale": 1
       },
       {
        "field": "brightness.night",
        "label": "night",
        "val": "10",
        "unit": "%",
        "step": 5,
        "scale": 1
       }
      ],
      "short": "On · 10 %",
      "spark_aria": "",
      "foot": "Last ran 01:08"
     }
    ]
   },
   {
    "room": "Wardrobe",
    "state": "someone there · light left off by hand",
    "cards": [
     {
      "id": "wardrobe_light",
      "name": "Wardrobe light",
      "recipe": "Motion light",
      "recipe_id": "motion_light",
      "on": true,
      "old": "",
      "line": [
       {
        "text": "Someone seen → Wardrobe LED by time of day · off after ",
        "cls": ""
       },
       {
        "text": "60 s",
        "cls": "k"
       },
       {
        "text": " empty",
        "cls": ""
       }
      ],
      "running": true,
      "held": true,
      "live": "Left off by hand at 00:58",
      "live_sub": "back once empty for 60 s",
      "live_cls": "",
      "spark": "",
      "map": [],
      "quick": [
       {
        "field": "brightness.day",
        "label": "Day",
        "val": "75",
        "unit": "%",
        "step": 5,
        "scale": 1
       },
       {
        "field": "brightness.evening",
        "label": "evening",
        "val": "25",
        "unit": "%",
        "step": 5,
        "scale": 1
       },
       {
        "field": "brightness.night",
        "label": "night",
        "val": "5",
        "unit": "%",
        "step": 5,
        "scale": 1
       }
      ],
      "short": "Left off by hand",
      "spark_aria": "",
      "foot": "Last ran 00:58"
     }
    ]
   },
   {
    "room": "Living Room",
    "state": "curtains closed",
    "cards": [
     {
      "id": "gentle_curtains",
      "name": "Gentle curtains",
      "recipe": "Gentle curtains",
      "recipe_id": "gentle_curtains",
      "on": true,
      "old": "",
      "line": [
       {
        "text": "Opens over ",
        "cls": ""
       },
       {
        "text": "20 min",
        "cls": "k"
       },
       {
        "text": ", slow start · closes over ",
        "cls": ""
       },
       {
        "text": "10 min",
        "cls": "k"
       }
      ],
      "running": false,
      "held": false,
      "live": "Not moving",
      "live_sub": "Opens over 20 min, slow start · closes over 10 min, even",
      "live_cls": "",
      "spark": "",
      "map": [],
      "quick": [
       {
        "field": "open_min",
        "label": "Open over",
        "val": "20",
        "unit": "min",
        "step": 5,
        "scale": 1
       },
       {
        "field": "close_min",
        "label": "Close over",
        "val": "10",
        "unit": "min",
        "step": 5,
        "scale": 1
       }
      ],
      "short": "Not moving",
      "spark_aria": "",
      "foot": "Last ran yesterday 07:30"
     }
    ]
   },
   {
    "room": "Pantry",
    "state": "",
    "cards": [
     {
      "id": "pantry_light",
      "name": "Pantry light",
      "recipe": "Motion light",
      "recipe_id": "motion_light",
      "on": false,
      "old": "Pantry Light",
      "line": [
       {
        "text": "Someone seen → Pantry Light on · off after ",
        "cls": ""
       },
       {
        "text": "20 s",
        "cls": "k"
       },
       {
        "text": " empty",
        "cls": ""
       },
       {
        "text": " · replaces the old ‘Pantry Light’",
        "cls": ""
       }
      ],
      "running": false,
      "held": false,
      "live": "",
      "live_sub": "",
      "live_cls": "",
      "spark": "",
      "map": [],
      "quick": [],
      "short": "Off",
      "foot": "Off · the old automation “Pantry Light” still runs until this is switched on"
     }
    ]
   },
   {
    "room": "House",
    "state": "not about a room",
    "cards": [
     {
      "id": "silent_battery_sensors",
      "name": "Silent battery sensors",
      "recipe": "Sensor watchdog",
      "recipe_id": "watchdog",
      "on": true,
      "old": "",
      "line": [
       {
        "text": "6 sensors silent for ",
        "cls": ""
       },
       {
        "text": "2 h",
        "cls": "k"
       },
       {
        "text": " → tell Phone",
        "cls": ""
       }
      ],
      "running": false,
      "held": false,
      "live": "All reporting",
      "live_sub": "Watching 6 sensors · tells after 2 h",
      "live_cls": "",
      "spark": "",
      "map": [],
      "quick": [
       {
        "field": "for_min",
        "label": "Silent for",
        "val": "2",
        "unit": "h",
        "step": 1,
        "scale": 60
       }
      ],
      "short": "All reporting",
      "spark_aria": "",
      "foot": "Last ran 00:00"
     },
     {
      "id": "washing_machine",
      "name": "Washing machine",
      "recipe": "Appliance finished",
      "recipe_id": "appliance",
      "on": true,
      "old": "",
      "line": [
       {
        "text": "Washing machine finishes → tell Phone time, energy and cost",
        "cls": ""
       }
      ],
      "running": false,
      "held": false,
      "live": "Not running",
      "live_sub": "Tells you when a cycle starts or finishes",
      "live_cls": "",
      "spark": "",
      "map": [],
      "quick": [],
      "short": "Not running",
      "spark_aria": "",
      "foot": "Last ran yesterday 19:20"
     }
    ]
   }
  ],
  "running_count": 5,
  "relations": [
   {
    "room": "Staircase · Staircase lights",
    "srcs": [
     {
      "cls": "node sensor",
      "name": "Staircase Down Motion Sensor",
      "sub": "within 2.6 m"
     },
     {
      "cls": "node sensor",
      "name": "Hallway Motion Sensor",
      "sub": "presence"
     }
    ],
    "block": "Direction",
    "sub": "evening and night · 30 s",
    "outs": [
     {
      "cls": "chip lt",
      "name": "Staircase LED"
     },
     {
      "cls": "chip lt",
      "name": "Handrail LED"
     },
     {
      "cls": "chip lt",
      "name": "Kitchen LED · going down"
     }
    ],
    "open": "staircase_lights"
   },
   {
    "room": "Staircase · Staircase Down Switch",
    "srcs": [
     {
      "cls": "node button",
      "name": "Staircase Down Switch",
      "sub": "3 buttons · single, double"
     }
    ],
    "block": "Button",
    "sub": "toggle · off · brightness steps",
    "outs": [
     {
      "cls": "chip lt",
      "name": "Kitchen LED"
     },
     {
      "cls": "chip lt",
      "name": "Kitchen Sink LED"
     },
     {
      "cls": "chip lt",
      "name": "Staircase LED"
     }
    ],
    "open": "staircase_down_switch"
   },
   {
    "room": "Bathroom · Bath fan",
    "srcs": [
     {
      "cls": "node sensor",
      "name": "Bathroom Temp Sensor",
      "sub": "humidity"
     }
    ],
    "block": "Humidity baseline",
    "sub": "+8 % in 10 min · back to +5 % or 60 min",
    "outs": [
     {
      "cls": "chip fn",
      "name": "Bathroom fan"
     }
    ],
    "open": "bath_fan"
   },
   {
    "room": "Bathroom · Bathroom switches",
    "srcs": [
     {
      "cls": "node button",
      "name": "Bathroom Inside Switch",
      "sub": "3 buttons · single, double"
     }
    ],
    "block": "Button",
    "sub": "toggle · off · brightness steps",
    "outs": [
     {
      "cls": "chip lt",
      "name": "Bathroom Ceiling Light"
     },
     {
      "cls": "chip lt",
      "name": "Bathroom LED"
     },
     {
      "cls": "chip lt",
      "name": "Mirror LED"
     },
     {
      "cls": "chip fn",
      "name": "Bathroom fan"
     }
    ],
    "open": "bathroom_switches"
   },
   {
    "room": "Toilet · Toilet fan",
    "srcs": [
     {
      "cls": "node event",
      "name": "Toilet LED",
      "sub": "turns off"
     }
    ],
    "block": "Clear the air",
    "sub": "15 min after the light goes off",
    "outs": [
     {
      "cls": "chip fn",
      "name": "Toilet fan"
     }
    ],
    "open": "toilet_fan"
   },
   {
    "room": "Toilet · Toilet light",
    "srcs": [
     {
      "cls": "node sensor",
      "name": "Toilet Presence Sensor",
      "sub": "presence"
     }
    ],
    "block": "Presence light",
    "sub": "off when nobody for 60 s",
    "outs": [
     {
      "cls": "chip lt",
      "name": "Toilet LED"
     }
    ],
    "open": "toilet_light"
   },
   {
    "room": "Hallway · Hallway light",
    "srcs": [
     {
      "cls": "node sensor",
      "name": "Hallway Motion Sensor",
      "sub": "presence"
     }
    ],
    "block": "Presence light",
    "sub": "off when nobody for 60 s",
    "outs": [
     {
      "cls": "chip lt",
      "name": "Hallway LED"
     }
    ],
    "open": "hallway_light"
   },
   {
    "room": "Wardrobe · Wardrobe light",
    "srcs": [
     {
      "cls": "node sensor",
      "name": "Wardrobe Sensor",
      "sub": "presence"
     }
    ],
    "block": "Presence light",
    "sub": "off when nobody for 60 s",
    "outs": [
     {
      "cls": "chip lt",
      "name": "Wardrobe LED"
     }
    ],
    "open": "wardrobe_light"
   }
  ],
  "day_line": {
   "day": "Today",
   "sun": "sunrise 07:58 · sunset 16:02",
   "spans": [
    {
     "period": "night",
     "from": "00:00",
     "to": "07:58",
     "left": 0.0,
     "width": 33.2
    },
    {
     "period": "day",
     "from": "07:58",
     "to": "16:02",
     "left": 33.2,
     "width": 33.6
    },
    {
     "period": "evening",
     "from": "16:02",
     "to": "23:00",
     "left": 66.8,
     "width": 29.0
    },
    {
     "period": "night",
     "from": "23:00",
     "to": "24:00",
     "left": 95.8,
     "width": 4.2
    }
   ],
   "now_pct": 4.9,
   "parts": [
    {
     "name": "Night",
     "when": "until 07:58"
    },
    {
     "name": "Day",
     "when": "07:58–16:02"
    },
    {
     "name": "Evening",
     "when": "16:02–23:00"
    },
    {
     "name": "Night",
     "when": "from 23:00"
    }
   ],
   "aria": "Night until 07:58, day 07:58 to 16:02, evening 16:02 to 23:00, night from 23:00",
   "text": "Night until 07:58 · Day 07:58–16:02 · Evening 16:02–23:00 · Night from 23:00"
  },
  "house": {
   "day": {
    "kind": "sunrise",
    "time": "00:00",
    "offset_min": 0
   },
   "evening": {
    "kind": "sunset",
    "time": "00:00",
    "offset_min": 0
   },
   "night": {
    "kind": "fixed",
    "time": "23:00",
    "offset_min": 0
   },
   "brightness": {
    "day": 70,
    "evening": 30,
    "night": 10
   },
   "on_after_s": 0,
   "off_after_s": 60,
   "pause": true,
   "pause_s": 60,
   "guard": true,
   "guard_min": 20,
   "steps": [
    5,
    25,
    50,
    75,
    100
   ],
   "start_low": {
    "evening": false,
    "night": true
   }
  }
 },
 "no_problems": [],
 "details": {
  "staircase_lights": {
   "id": "staircase_lights",
   "name": "Staircase lights",
   "room": "Staircase",
   "on": true,
   "area_id": "staircase",
   "recipe_id": "staircase",
   "old": "",
   "overrides": {},
   "names": {
    "binary_sensor.stairs_bottom": "Staircase Down Motion Sensor",
    "binary_sensor.stairs_top": "Hallway Motion Sensor",
    "sensor.stairs_bottom_distance": "Staircase Down Distance",
    "light.staircase_led": "Staircase LED",
    "light.handrail_led": "Handrail LED",
    "light.kitchen_led": "Kitchen LED",
    "binary_sensor.entryway": "Entryway Motion Sensor"
   },
   "does": [
    {
     "text": "Evening and night:",
     "cls": "w"
    },
    {
     "text": "bottom",
     "cls": "chip sn"
    },
    {
     "text": "or",
     "cls": "w"
    },
    {
     "text": "top",
     "cls": "chip sn"
    },
    {
     "text": "sensor sees someone →",
     "cls": "w"
    },
    {
     "text": "Staircase LED",
     "cls": "chip lt"
    },
    {
     "text": "Handrail LED",
     "cls": "chip lt"
    },
    {
     "text": "on · going down also",
     "cls": "w"
    },
    {
     "text": "Kitchen LED",
     "cls": "chip lt"
    },
    {
     "text": "for",
     "cls": "w"
    },
    {
     "text": "3 min",
     "cls": "chip num"
    }
   ],
   "hero": "↓ Going down",
   "hero_sub": "Kitchen LED 40 % until 01:12",
   "hero_cls": "down",
   "facts": [
    {
     "k": "Time of day",
     "v": "Night · until 07:58"
    },
    {
     "k": "Staircase LED · Handrail LED",
     "v": "10 %"
    },
    {
     "k": "Kitchen LED",
     "v": "40 %"
    },
    {
     "k": "Entryway Motion Sensor",
     "v": "nobody · not keeping it on"
    },
    {
     "k": "Today",
     "v": "1 up · 1 down · 1 walk-pasts ignored"
    }
   ],
   "log": [
    {
     "t": "01:09",
     "what": "Staircase · going down (5.5 s, 2.4 m)",
     "why": "Stairs 10 %, Kitchen LED 40 % for 3 min"
    },
    {
     "t": "00:47",
     "what": "Staircase · going up (2.5 s, 2.3 m)",
     "why": "Stairs 10 %"
    }
   ],
   "chart": null,
   "trip": {
    "last": {
     "dir": "down",
     "s": 5.5,
     "m": 2.4,
     "first": {
      "end": "top",
      "name": "Hallway Motion Sensor",
      "at": "01:09:12"
     },
     "second": {
      "end": "bottom",
      "name": "Staircase Down Motion Sensor",
      "at": "01:09:17"
     }
    },
    "dots": [
     {
      "cls": "cd-dot down",
      "style": "left:18.3%"
     },
     {
      "cls": "cd-dot up",
      "style": "left:8.3%"
     },
     {
      "cls": "cd-dot down",
      "style": "left:29.3%"
     },
     {
      "cls": "cd-dot up",
      "style": "left:9.0%"
     },
     {
      "cls": "cd-dot down",
      "style": "left:81.7%"
     }
    ],
    "rows": [
     {
      "t": "01:09",
      "dir": "Down",
      "dirCls": "dir down",
      "s": "5.5 s",
      "m": "2.4 m",
      "did": "Stairs 10 %, Kitchen LED 40 % for 3 min"
     },
     {
      "t": "00:47",
      "dir": "Up",
      "dirCls": "dir up",
      "s": "2.5 s",
      "m": "2.3 m",
      "did": "Stairs 10 %"
     },
     {
      "t": "00:14",
      "dir": "One end",
      "dirCls": "dir near",
      "s": "—",
      "m": "3.9 m",
      "did": "Ignored: farther than 2.6 m"
     },
     {
      "t": "22:46",
      "dir": "Down",
      "dirCls": "dir down",
      "s": "8.8 s",
      "m": "2.4 m",
      "did": "Stairs 30 %, Kitchen LED 60 %"
     },
     {
      "t": "22:41",
      "dir": "Up",
      "dirCls": "dir up",
      "s": "2.7 s",
      "m": "2.3 m",
      "did": "Stairs 30 %"
     },
     {
      "t": "22:39",
      "dir": "Down",
      "dirCls": "dir down",
      "s": "24.5 s",
      "m": "2.5 m",
      "did": "Stairs 30 %, Kitchen LED 60 % · a slow one"
     },
     {
      "t": "20:14",
      "dir": "One end",
      "dirCls": "dir near",
      "s": "—",
      "m": "2.4 m",
      "did": "One end only · stairs lit 20 s"
     }
    ],
    "summary": "2 up, 3 down, 1 at one end only",
    "calibration": "With 2.6 m at the bottom: no trip missed, 1 of 2 walk-pasts ignored. At a 15 s window, 1 trip would be missed.",
    "window_s": 30
   },
   "cdown": null,
   "steps": [
    {
     "kw": "WHEN",
     "kw_cls": "kw when",
     "parts": [
      {
       "text": "Staircase Down Motion Sensor",
       "cls": "chip sn"
      },
      {
       "text": "sees someone within",
       "cls": "w"
      },
      {
       "text": "2.6 m",
       "cls": "chip num"
      },
      {
       "text": "· or",
       "cls": "w"
      },
      {
       "text": "Hallway Motion Sensor",
       "cls": "chip sn"
      },
      {
       "text": "does",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false
    },
    {
     "kw": "IF",
     "kw_cls": "kw if",
     "parts": [
      {
       "text": "it is",
       "cls": "w"
      },
      {
       "text": "evening",
       "cls": "chip"
      },
      {
       "text": "or",
       "cls": "w"
      },
      {
       "text": "night",
       "cls": "chip"
      }
     ],
     "note": "",
     "ind": false
    },
    {
     "kw": "THEN",
     "kw_cls": "kw then",
     "parts": [
      {
       "text": "Staircase LED",
       "cls": "chip lt"
      },
      {
       "text": "Handrail LED",
       "cls": "chip lt"
      },
      {
       "text": "on at",
       "cls": "w"
      },
      {
       "text": "30 %",
       "cls": "chip num"
      },
      {
       "text": "evening,",
       "cls": "w"
      },
      {
       "text": "10 %",
       "cls": "chip num"
      },
      {
       "text": "night",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false
    },
    {
     "kw": "BLOCK",
     "kw_cls": "kw blk",
     "parts": [
      {
       "text": "Direction",
       "cls": ""
      },
      {
       "text": "— bottom then top within",
       "cls": "w"
      },
      {
       "text": "30 s",
       "cls": "chip num"
      },
      {
       "text": "is up, the other way down",
       "cls": "w"
      }
     ],
     "note": "Remembers which end saw someone first, through a restart. Every trip shows in Trips.",
     "ind": false
    },
    {
     "kw": "up",
     "kw_cls": "kw br",
     "parts": [
      {
       "text": "then",
       "cls": "w"
      },
      {
       "text": "Staircase LED",
       "cls": "chip lt"
      },
      {
       "text": "Handrail LED",
       "cls": "chip lt"
      },
      {
       "text": "off after",
       "cls": "w"
      },
      {
       "text": "10 s",
       "cls": "chip num"
      }
     ],
     "note": "",
     "ind": true
    },
    {
     "kw": "down",
     "kw_cls": "kw br",
     "parts": [
      {
       "text": "then",
       "cls": "w"
      },
      {
       "text": "Kitchen LED",
       "cls": "chip lt"
      },
      {
       "text": "on at",
       "cls": "w"
      },
      {
       "text": "60 %",
       "cls": "chip num"
      },
      {
       "text": "40 %",
       "cls": "chip num"
      },
      {
       "text": "for",
       "cls": "w"
      },
      {
       "text": "3 min",
       "cls": "chip num"
      },
      {
       "text": "· longer while",
       "cls": "w"
      },
      {
       "text": "Entryway Motion Sensor",
       "cls": "chip sn"
      },
      {
       "text": "sees someone · stairs off after",
       "cls": "w"
      },
      {
       "text": "10 s",
       "cls": "chip num"
      }
     ],
     "note": "",
     "ind": true
    },
    {
     "kw": "one end",
     "kw_cls": "kw br",
     "parts": [
      {
       "text": "then",
       "cls": "w"
      },
      {
       "text": "Staircase LED",
       "cls": "chip lt"
      },
      {
       "text": "Handrail LED",
       "cls": "chip lt"
      },
      {
       "text": "off after",
       "cls": "w"
      },
      {
       "text": "20 s",
       "cls": "chip num"
      }
     ],
     "note": "",
     "ind": true
    }
   ],
   "recipe_note": "Made from the Staircase recipe. Changing a step keeps your version and drops the form; the recipe stays in New automation.",
   "form": {
    "bottom": "binary_sensor.stairs_bottom",
    "top": "binary_sensor.stairs_top",
    "bottom_distance": "sensor.stairs_bottom_distance",
    "max_m": 2.6,
    "window_s": 30,
    "lights": [
     "light.staircase_led",
     "light.handrail_led"
    ],
    "evening_pct": 30,
    "night_pct": 10,
    "off_after_s": 10,
    "one_end_s": 20,
    "down_lights": [
     "light.kitchen_led"
    ],
    "down_evening_pct": 60,
    "down_night_pct": 40,
    "down_for_s": 180,
    "keep_on_while": "binary_sensor.entryway"
   },
   "fields": [
    {
     "key": "bottom",
     "kind": "entity",
     "default": null,
     "house_key": null
    },
    {
     "key": "top",
     "kind": "entity",
     "default": null,
     "house_key": null
    },
    {
     "key": "bottom_distance",
     "kind": "entity",
     "default": null,
     "house_key": null
    },
    {
     "key": "max_m",
     "kind": "metres",
     "default": 2.6,
     "house_key": null
    },
    {
     "key": "window_s",
     "kind": "seconds",
     "default": 30,
     "house_key": null
    },
    {
     "key": "lights",
     "kind": "entities",
     "default": [],
     "house_key": null
    },
    {
     "key": "evening_pct",
     "kind": "percent",
     "default": null,
     "house_key": "brightness.evening"
    },
    {
     "key": "night_pct",
     "kind": "percent",
     "default": null,
     "house_key": "brightness.night"
    },
    {
     "key": "off_after_s",
     "kind": "seconds",
     "default": 10,
     "house_key": null
    },
    {
     "key": "one_end_s",
     "kind": "seconds",
     "default": 20,
     "house_key": null
    },
    {
     "key": "down_lights",
     "kind": "entities",
     "default": [],
     "house_key": null
    },
    {
     "key": "down_evening_pct",
     "kind": "percent",
     "default": 60,
     "house_key": null
    },
    {
     "key": "down_night_pct",
     "kind": "percent",
     "default": 40,
     "house_key": null
    },
    {
     "key": "down_for_s",
     "kind": "seconds",
     "default": 180,
     "house_key": null
    },
    {
     "key": "keep_on_while",
     "kind": "entity",
     "default": null,
     "house_key": null
    }
   ],
   "house_from": [
    "evening_pct",
    "night_pct"
   ]
  },
  "staircase_down_switch": {
   "id": "staircase_down_switch",
   "name": "Staircase Down Switch",
   "room": "Staircase",
   "on": true,
   "area_id": "staircase",
   "recipe_id": "wall_switch",
   "old": "",
   "overrides": {},
   "names": {
    "light.kitchen_led": "Kitchen LED",
    "light.kitchen_sink_led": "Kitchen Sink LED",
    "light.staircase_led": "Staircase LED"
   },
   "does": [
    {
     "text": "Each button of",
     "cls": "w"
    },
    {
     "text": "Staircase Down Switch",
     "cls": "chip sn"
    },
    {
     "text": "→ toggle",
     "cls": "w"
    },
    {
     "text": "Kitchen LED",
     "cls": "chip lt"
    },
    {
     "text": "Staircase LED",
     "cls": "chip lt"
    },
    {
     "text": "· double click: brightness steps · top left: Kitchen LED, Kitchen Sink LED off",
     "cls": "w"
    }
   ],
   "hero": "Last press 00:31",
   "hero_sub": "Bottom right, single → Staircase LED off",
   "hero_cls": "",
   "facts": [],
   "log": [
    {
     "t": "00:31",
     "what": "Bottom right · single",
     "why": "Staircase LED off"
    }
   ],
   "chart": null,
   "trip": null,
   "cdown": null,
   "steps": [
    {
     "kw": "WHEN",
     "kw_cls": "kw when",
     "parts": [
      {
       "text": "Top left",
       "cls": "chip"
      },
      {
       "text": "is pressed",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false
    },
    {
     "kw": "BLOCK",
     "kw_cls": "kw blk",
     "parts": [
      {
       "text": "button",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false
    },
    {
     "kw": "single",
     "kw_cls": "kw br",
     "parts": [
      {
       "text": "then",
       "cls": "w"
      },
      {
       "text": "Kitchen LED",
       "cls": "chip lt"
      },
      {
       "text": "+",
       "cls": "w"
      },
      {
       "text": "Kitchen Sink LED",
       "cls": "chip lt"
      },
      {
       "text": "off",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": true
    },
    {
     "kw": "WHEN",
     "kw_cls": "kw when",
     "parts": [
      {
       "text": "Bottom left",
       "cls": "chip"
      },
      {
       "text": "is pressed",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false
    },
    {
     "kw": "BLOCK",
     "kw_cls": "kw blk",
     "parts": [
      {
       "text": "button",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false
    },
    {
     "kw": "single",
     "kw_cls": "kw br",
     "parts": [
      {
       "text": "then",
       "cls": "w"
      },
      {
       "text": "Kitchen LED",
       "cls": "chip lt"
      },
      {
       "text": "toggled",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": true
    },
    {
     "kw": "double",
     "kw_cls": "kw br",
     "parts": [
      {
       "text": "then",
       "cls": "w"
      },
      {
       "text": "Kitchen LED",
       "cls": "chip lt"
      },
      {
       "text": "step",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": true
    },
    {
     "kw": "WHEN",
     "kw_cls": "kw when",
     "parts": [
      {
       "text": "Bottom right",
       "cls": "chip"
      },
      {
       "text": "is pressed",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false
    },
    {
     "kw": "BLOCK",
     "kw_cls": "kw blk",
     "parts": [
      {
       "text": "button",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false
    },
    {
     "kw": "single",
     "kw_cls": "kw br",
     "parts": [
      {
       "text": "then",
       "cls": "w"
      },
      {
       "text": "Staircase LED",
       "cls": "chip lt"
      },
      {
       "text": "toggled",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": true
    },
    {
     "kw": "double",
     "kw_cls": "kw br",
     "parts": [
      {
       "text": "then",
       "cls": "w"
      },
      {
       "text": "Staircase LED",
       "cls": "chip lt"
      },
      {
       "text": "step",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": true
    }
   ],
   "recipe_note": "Made from the Wall switch recipe. Changing a step keeps your version and drops the form; the recipe stays in New automation.",
   "form": {
    "devices": [
     {
      "device_id": "dev1",
      "topic": "zigbee2mqtt/Staircase Down Switch/action"
     }
    ],
    "buttons": {
     "dev1|Top left": {
      "single": {
       "do": "off",
       "targets": [
        "light.kitchen_led",
        "light.kitchen_sink_led"
       ]
      }
     },
     "dev1|Bottom left": {
      "single": {
       "do": "toggle",
       "targets": [
        "light.kitchen_led"
       ]
      },
      "double": {
       "do": "step",
       "light": "light.kitchen_led"
      }
     },
     "dev1|Bottom right": {
      "single": {
       "do": "toggle",
       "targets": [
        "light.staircase_led"
       ]
      },
      "double": {
       "do": "step",
       "light": "light.staircase_led"
      }
     }
    },
    "steps": [
     5,
     25,
     50,
     75,
     100
    ],
    "start_low": {
     "evening": false,
     "night": true
    },
    "lights": {}
   },
   "fields": [
    {
     "key": "devices",
     "kind": "switches",
     "default": [],
     "house_key": null
    },
    {
     "key": "buttons",
     "kind": "buttons",
     "default": {},
     "house_key": null
    },
    {
     "key": "steps",
     "kind": "steps",
     "default": null,
     "house_key": "steps"
    },
    {
     "key": "start_low",
     "kind": "start_low",
     "default": null,
     "house_key": "start_low"
    },
    {
     "key": "lights",
     "kind": "light_settings",
     "default": {},
     "house_key": null
    }
   ],
   "house_from": [
    "steps",
    "start_low"
   ]
  },
  "bath_fan": {
   "id": "bath_fan",
   "name": "Bath fan",
   "room": "Bathroom",
   "on": true,
   "area_id": "bathroom",
   "recipe_id": "fan",
   "old": "",
   "overrides": {},
   "names": {
    "switch.bath_fan": "Bathroom fan",
    "sensor.bath_humidity": "Bathroom Temp Sensor",
    "light.bath_led": "Bathroom LED"
   },
   "does": [
    {
     "text": "By hand, or when",
     "cls": "w"
    },
    {
     "text": "Bathroom Temp Sensor",
     "cls": "chip sn"
    },
    {
     "text": "rises",
     "cls": "w"
    },
    {
     "text": "8 %",
     "cls": "chip num"
    },
    {
     "text": "within",
     "cls": "w"
    },
    {
     "text": "10 min",
     "cls": "chip num"
    },
    {
     "text": "→",
     "cls": "w"
    },
    {
     "text": "Bathroom fan",
     "cls": "chip fn"
    },
    {
     "text": "on · off at",
     "cls": "w"
    },
    {
     "text": "+5 %",
     "cls": "chip num"
    },
    {
     "text": "above before, or",
     "cls": "w"
    },
    {
     "text": "15 min",
     "cls": "chip num"
    },
    {
     "text": "after the light goes off · at most",
     "cls": "w"
    },
    {
     "text": "60 min",
     "cls": "chip num"
    }
   ],
   "hero": "On 18 min",
   "hero_sub": "Humidity 66 %, started at 51 % · off at ≤ 56 % or 01:52",
   "hero_cls": "",
   "facts": [
    {
     "k": "Why it’s on",
     "v": "humidity rose 51 → 63 % in 6 min"
    },
    {
     "k": "Before the bath",
     "v": "51 % · remembered"
    },
    {
     "k": "Off at",
     "v": "≤ 56 % (51 + 5), or 01:52"
    }
   ],
   "log": [
    {
     "t": "00:52",
     "what": "Bath fan on · humidity 51 → 63 % in 6 min",
     "why": "51 % remembered · off at ≤ 56 % or 01:52"
    }
   ],
   "chart": {
    "points": "0,80 31.4,77.2 42.9,68.8 51.4,46.4 65.7,1.6 82.9,21.2 97.1,38 100,38",
    "base_y": 80,
    "off_y": 66,
    "baseline": 51.0,
    "off_at": 56.0,
    "y_labels": [
     {
      "top": 0,
      "text": "80"
     },
     {
      "top": 50,
      "text": "62"
     },
     {
      "top": 100,
      "text": "44"
     }
    ],
    "x": [
     {
      "left": 0,
      "text": "00:35"
     },
     {
      "left": 48.6,
      "text": "fan on 00:52"
     },
     {
      "left": 90,
      "text": "now 01:10"
     }
    ],
    "fan_left": 48.6,
    "aria": "Humidity over the last 35 minutes: 51 % before, up to 79 %, now 66 %; the fan goes off at 56 %"
   },
   "trip": null,
   "cdown": null,
   "steps": [
    {
     "kw": "WHEN",
     "kw_cls": "kw when",
     "parts": [
      {
       "text": "Bathroom fan",
       "cls": "chip sn"
      },
      {
       "text": "turns on",
       "cls": "w"
      },
      {
       "text": "· or",
       "cls": "w"
      },
      {
       "text": "Bathroom Temp Sensor",
       "cls": "chip sn"
      },
      {
       "text": "rises",
       "cls": "w"
      },
      {
       "text": "8 %",
       "cls": "chip num"
      },
      {
       "text": "in",
       "cls": "w"
      },
      {
       "text": "10 min",
       "cls": "chip num"
      },
      {
       "text": "· or",
       "cls": "w"
      },
      {
       "text": "Bathroom Temp Sensor",
       "cls": "chip sn"
      },
      {
       "text": "is above",
       "cls": "w"
      },
      {
       "text": "75",
       "cls": "chip num"
      }
     ],
     "note": "",
     "ind": false
    },
    {
     "kw": "IF",
     "kw_cls": "kw if",
     "parts": [
      {
       "text": "only if",
       "cls": "w"
      },
      {
       "text": "rise or level",
       "cls": "chip"
      }
     ],
     "note": "",
     "ind": false
    },
    {
     "kw": "THEN",
     "kw_cls": "kw then",
     "parts": [
      {
       "text": "Bathroom fan",
       "cls": "chip"
      },
      {
       "text": "on",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false
    },
    {
     "kw": "BLOCK",
     "kw_cls": "kw blk",
     "parts": [
      {
       "text": "fan rule",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false
    },
    {
     "kw": "rise",
     "kw_cls": "kw br",
     "parts": [
      {
       "text": "then",
       "cls": "w"
      },
      {
       "text": "Bathroom fan",
       "cls": "chip"
      },
      {
       "text": "off",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": true
    },
    {
     "kw": "by hand",
     "kw_cls": "kw br",
     "parts": [
      {
       "text": "then",
       "cls": "w"
      },
      {
       "text": "Bathroom fan",
       "cls": "chip"
      },
      {
       "text": "off",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": true
    },
    {
     "kw": "at most",
     "kw_cls": "kw br",
     "parts": [
      {
       "text": "then",
       "cls": "w"
      },
      {
       "text": "Bathroom fan",
       "cls": "chip"
      },
      {
       "text": "off",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": true
    }
   ],
   "recipe_note": "Made from the Fan recipe. Changing a step keeps your version and drops the form; the recipe stays in New automation.",
   "form": {
    "fan": "switch.bath_fan",
    "humidity": "sensor.bath_humidity",
    "light": "light.bath_led",
    "by_hand": true,
    "auto_rise_by": 8,
    "auto_within_s": 600,
    "auto_level": 75,
    "margin": 5,
    "after_s": 900,
    "max_s": 3600,
    "handover_by": null,
    "handover_within_s": null,
    "start_event": null,
    "on_light_back": "cancel"
   },
   "fields": [
    {
     "key": "fan",
     "kind": "entity",
     "default": null,
     "house_key": null
    },
    {
     "key": "humidity",
     "kind": "entity",
     "default": null,
     "house_key": null
    },
    {
     "key": "light",
     "kind": "entity",
     "default": null,
     "house_key": null
    },
    {
     "key": "by_hand",
     "kind": "bool",
     "default": true,
     "house_key": null
    },
    {
     "key": "auto_rise_by",
     "kind": "percent",
     "default": 8,
     "house_key": null
    },
    {
     "key": "auto_within_s",
     "kind": "seconds",
     "default": 600,
     "house_key": null
    },
    {
     "key": "auto_level",
     "kind": "percent",
     "default": 75,
     "house_key": null
    },
    {
     "key": "margin",
     "kind": "percent",
     "default": 5,
     "house_key": null
    },
    {
     "key": "after_s",
     "kind": "seconds",
     "default": 900,
     "house_key": null
    },
    {
     "key": "max_s",
     "kind": "seconds",
     "default": 3600,
     "house_key": null
    },
    {
     "key": "handover_by",
     "kind": "percent",
     "default": null,
     "house_key": null
    },
    {
     "key": "handover_within_s",
     "kind": "seconds",
     "default": null,
     "house_key": null
    },
    {
     "key": "start_event",
     "kind": "trigger",
     "default": null,
     "house_key": null
    },
    {
     "key": "on_light_back",
     "kind": "choice",
     "default": "cancel",
     "house_key": null
    }
   ],
   "house_from": []
  },
  "bathroom_switches": {
   "id": "bathroom_switches",
   "name": "Bathroom switches",
   "room": "Bathroom",
   "on": true,
   "area_id": "bathroom",
   "recipe_id": "wall_switch",
   "old": "",
   "overrides": {},
   "names": {
    "light.bath_ceiling": "Bathroom Ceiling Light",
    "light.bath_led": "Bathroom LED",
    "light.mirror_led": "Mirror LED",
    "switch.bath_fan": "Bathroom fan"
   },
   "does": [
    {
     "text": "Each button of",
     "cls": "w"
    },
    {
     "text": "Bathroom Inside Switch",
     "cls": "chip sn"
    },
    {
     "text": "→ toggle",
     "cls": "w"
    },
    {
     "text": "Bathroom Ceiling Light",
     "cls": "chip lt"
    },
    {
     "text": "Bathroom LED",
     "cls": "chip lt"
    },
    {
     "text": "Mirror LED",
     "cls": "chip lt"
    },
    {
     "text": "Bathroom fan",
     "cls": "chip lt"
    },
    {
     "text": "· double click: brightness steps",
     "cls": "w"
    }
   ],
   "hero": "Last press 00:50",
   "hero_sub": "Bottom, single → Bathroom LED 10 %, Mirror LED off",
   "hero_cls": "",
   "facts": [],
   "log": [],
   "chart": null,
   "trip": null,
   "cdown": null,
   "steps": [
    {
     "kw": "WHEN",
     "kw_cls": "kw when",
     "parts": [
      {
       "text": "Top",
       "cls": "chip"
      },
      {
       "text": "is pressed",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false
    },
    {
     "kw": "BLOCK",
     "kw_cls": "kw blk",
     "parts": [
      {
       "text": "button",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false
    },
    {
     "kw": "single",
     "kw_cls": "kw br",
     "parts": [
      {
       "text": "then",
       "cls": "w"
      },
      {
       "text": "Bathroom Ceiling Light",
       "cls": "chip lt"
      },
      {
       "text": "toggled",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": true
    },
    {
     "kw": "WHEN",
     "kw_cls": "kw when",
     "parts": [
      {
       "text": "Bottom",
       "cls": "chip"
      },
      {
       "text": "is pressed",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false
    },
    {
     "kw": "BLOCK",
     "kw_cls": "kw blk",
     "parts": [
      {
       "text": "button",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false
    },
    {
     "kw": "single",
     "kw_cls": "kw br",
     "parts": [
      {
       "text": "then",
       "cls": "w"
      },
      {
       "text": "Bathroom LED",
       "cls": "chip lt"
      },
      {
       "text": "+",
       "cls": "w"
      },
      {
       "text": "Mirror LED",
       "cls": "chip lt"
      },
      {
       "text": "toggled",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": true
    },
    {
     "kw": "double",
     "kw_cls": "kw br",
     "parts": [
      {
       "text": "then",
       "cls": "w"
      },
      {
       "text": "Bathroom LED",
       "cls": "chip lt"
      },
      {
       "text": "step",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": true
    },
    {
     "kw": "WHEN",
     "kw_cls": "kw when",
     "parts": [
      {
       "text": "Right",
       "cls": "chip"
      },
      {
       "text": "is pressed",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false
    },
    {
     "kw": "BLOCK",
     "kw_cls": "kw blk",
     "parts": [
      {
       "text": "button",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false
    },
    {
     "kw": "single",
     "kw_cls": "kw br",
     "parts": [
      {
       "text": "then",
       "cls": "w"
      },
      {
       "text": "Bathroom fan",
       "cls": "chip"
      },
      {
       "text": "toggled",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": true
    }
   ],
   "recipe_note": "Made from the Wall switch recipe. Changing a step keeps your version and drops the form; the recipe stays in New automation.",
   "form": {
    "devices": [
     {
      "device_id": "dev2",
      "topic": "zigbee2mqtt/Bathroom Inside Switch/action"
     }
    ],
    "buttons": {
     "dev2|Top": {
      "single": {
       "do": "toggle",
       "targets": [
        "light.bath_ceiling"
       ]
      }
     },
     "dev2|Bottom": {
      "single": {
       "do": "toggle",
       "targets": [
        "light.bath_led",
        "light.mirror_led"
       ]
      },
      "double": {
       "do": "step",
       "light": "light.bath_led"
      }
     },
     "dev2|Right": {
      "single": {
       "do": "toggle",
       "targets": [
        "switch.bath_fan"
       ]
      }
     }
    },
    "steps": [
     5,
     25,
     50,
     75,
     100
    ],
    "start_low": {
     "evening": false,
     "night": true
    },
    "lights": {}
   },
   "fields": [
    {
     "key": "devices",
     "kind": "switches",
     "default": [],
     "house_key": null
    },
    {
     "key": "buttons",
     "kind": "buttons",
     "default": {},
     "house_key": null
    },
    {
     "key": "steps",
     "kind": "steps",
     "default": null,
     "house_key": "steps"
    },
    {
     "key": "start_low",
     "kind": "start_low",
     "default": null,
     "house_key": "start_low"
    },
    {
     "key": "lights",
     "kind": "light_settings",
     "default": {},
     "house_key": null
    }
   ],
   "house_from": [
    "steps",
    "start_low"
   ]
  },
  "toilet_fan": {
   "id": "toilet_fan",
   "name": "Toilet fan",
   "room": "Toilet",
   "on": true,
   "area_id": "toilet",
   "recipe_id": "fan",
   "old": "",
   "overrides": {},
   "names": {
    "switch.toilet_fan": "Toilet fan",
    "light.toilet_led": "Toilet LED"
   },
   "does": [
    {
     "text": "Turned on by hand →",
     "cls": "w"
    },
    {
     "text": "Toilet fan",
     "cls": "chip fn"
    },
    {
     "text": "off",
     "cls": "w"
    },
    {
     "text": "15 min",
     "cls": "chip num"
    },
    {
     "text": "after",
     "cls": "w"
    },
    {
     "text": "Toilet LED",
     "cls": "chip lt"
    },
    {
     "text": "goes off · at most",
     "cls": "w"
    },
    {
     "text": "60 min",
     "cls": "chip num"
    }
   ],
   "hero": "Clearing the air",
   "hero_sub": "Light off 01:04 · 9 min left · off at 01:19",
   "hero_cls": "",
   "facts": [
    {
     "k": "Started by",
     "v": "Toilet LED turned off by hand, 01:04"
    },
    {
     "k": "Fan",
     "v": "on since 00:55"
    },
    {
     "k": "If the light comes back on",
     "v": "the countdown stops"
    }
   ],
   "log": [
    {
     "t": "01:04",
     "what": "Toilet LED turned off by hand",
     "why": "Toilet fan clears the air · off at 01:19"
    }
   ],
   "chart": null,
   "trip": null,
   "cdown": {
    "total_min": 15.0,
    "left_min": 9,
    "gone_min": 6.0,
    "pct": 40.0,
    "aria": "6 of 15 minutes gone"
   },
   "steps": [
    {
     "kw": "WHEN",
     "kw_cls": "kw when",
     "parts": [
      {
       "text": "Toilet fan",
       "cls": "chip sn"
      },
      {
       "text": "turns on",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false
    },
    {
     "kw": "BLOCK",
     "kw_cls": "kw blk",
     "parts": [
      {
       "text": "fan rule",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false
    },
    {
     "kw": "rise",
     "kw_cls": "kw br",
     "parts": [
      {
       "text": "then",
       "cls": "w"
      },
      {
       "text": "Toilet fan",
       "cls": "chip"
      },
      {
       "text": "off",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": true
    },
    {
     "kw": "by hand",
     "kw_cls": "kw br",
     "parts": [
      {
       "text": "then",
       "cls": "w"
      },
      {
       "text": "Toilet fan",
       "cls": "chip"
      },
      {
       "text": "off",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": true
    },
    {
     "kw": "at most",
     "kw_cls": "kw br",
     "parts": [
      {
       "text": "then",
       "cls": "w"
      },
      {
       "text": "Toilet fan",
       "cls": "chip"
      },
      {
       "text": "off",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": true
    }
   ],
   "recipe_note": "Made from the Fan recipe. Changing a step keeps your version and drops the form; the recipe stays in New automation.",
   "form": {
    "fan": "switch.toilet_fan",
    "humidity": null,
    "light": "light.toilet_led",
    "by_hand": true,
    "auto_rise_by": 0,
    "auto_within_s": 600,
    "auto_level": 0,
    "margin": 5,
    "after_s": 900,
    "max_s": 3600,
    "handover_by": null,
    "handover_within_s": null,
    "start_event": null,
    "on_light_back": "cancel"
   },
   "fields": [
    {
     "key": "fan",
     "kind": "entity",
     "default": null,
     "house_key": null
    },
    {
     "key": "humidity",
     "kind": "entity",
     "default": null,
     "house_key": null
    },
    {
     "key": "light",
     "kind": "entity",
     "default": null,
     "house_key": null
    },
    {
     "key": "by_hand",
     "kind": "bool",
     "default": true,
     "house_key": null
    },
    {
     "key": "auto_rise_by",
     "kind": "percent",
     "default": 8,
     "house_key": null
    },
    {
     "key": "auto_within_s",
     "kind": "seconds",
     "default": 600,
     "house_key": null
    },
    {
     "key": "auto_level",
     "kind": "percent",
     "default": 75,
     "house_key": null
    },
    {
     "key": "margin",
     "kind": "percent",
     "default": 5,
     "house_key": null
    },
    {
     "key": "after_s",
     "kind": "seconds",
     "default": 900,
     "house_key": null
    },
    {
     "key": "max_s",
     "kind": "seconds",
     "default": 3600,
     "house_key": null
    },
    {
     "key": "handover_by",
     "kind": "percent",
     "default": null,
     "house_key": null
    },
    {
     "key": "handover_within_s",
     "kind": "seconds",
     "default": null,
     "house_key": null
    },
    {
     "key": "start_event",
     "kind": "trigger",
     "default": null,
     "house_key": null
    },
    {
     "key": "on_light_back",
     "kind": "choice",
     "default": "cancel",
     "house_key": null
    }
   ],
   "house_from": []
  },
  "toilet_light": {
   "id": "toilet_light",
   "name": "Toilet light",
   "room": "Toilet",
   "on": true,
   "area_id": "toilet",
   "recipe_id": "motion_light",
   "old": "",
   "overrides": {},
   "names": {
    "binary_sensor.toilet": "Toilet Presence Sensor",
    "light.toilet_led": "Toilet LED"
   },
   "does": [
    {
     "text": "While",
     "cls": "w"
    },
    {
     "text": "Toilet Presence Sensor",
     "cls": "chip sn"
    },
    {
     "text": "sees someone →",
     "cls": "w"
    },
    {
     "text": "Toilet LED",
     "cls": "chip lt"
    },
    {
     "text": "by time of day · off after nobody for",
     "cls": "w"
    },
    {
     "text": "60 s",
     "cls": "chip num"
    }
   ],
   "hero": "Off",
   "hero_sub": "",
   "hero_cls": "",
   "facts": [],
   "log": [],
   "chart": null,
   "trip": null,
   "cdown": null,
   "steps": [
    {
     "kw": "WHEN",
     "kw_cls": "kw when",
     "parts": [
      {
       "text": "Toilet Presence Sensor",
       "cls": "chip sn"
      },
      {
       "text": "turns on",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false
    },
    {
     "kw": "BLOCK",
     "kw_cls": "kw blk",
     "parts": [
      {
       "text": "presence light",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false
    }
   ],
   "recipe_note": "Made from the Motion light recipe. Changing a step keeps your version and drops the form; the recipe stays in New automation.",
   "form": {
    "sensors": [
     "binary_sensor.toilet"
    ],
    "lights": {
     "day": {
      "regular": [],
      "dimmable": [
       "light.toilet_led"
      ]
     },
     "evening": {
      "regular": [],
      "dimmable": [
       "light.toilet_led"
      ]
     },
     "night": {
      "regular": [],
      "dimmable": [
       "light.toilet_led"
      ]
     }
    },
    "distance_sensors": [],
    "max_distance_m": null,
    "ranges": [],
    "pause_lights": null,
    "on_after_s": 0,
    "off_after_s": 60,
    "brightness": {
     "day": 70,
     "evening": 30,
     "night": 10
    }
   },
   "fields": [
    {
     "key": "sensors",
     "kind": "entities",
     "default": [],
     "house_key": null
    },
    {
     "key": "lights",
     "kind": "period_lights",
     "default": {
      "day": {
       "regular": [],
       "dimmable": []
      },
      "evening": {
       "regular": [],
       "dimmable": []
      },
      "night": {
       "regular": [],
       "dimmable": []
      }
     },
     "house_key": null
    },
    {
     "key": "distance_sensors",
     "kind": "entities",
     "default": [],
     "house_key": null
    },
    {
     "key": "max_distance_m",
     "kind": "metres",
     "default": null,
     "house_key": null
    },
    {
     "key": "ranges",
     "kind": "ranges",
     "default": [],
     "house_key": null
    },
    {
     "key": "pause_lights",
     "kind": "entities",
     "default": null,
     "house_key": null
    },
    {
     "key": "on_after_s",
     "kind": "seconds",
     "default": null,
     "house_key": "on_after_s"
    },
    {
     "key": "off_after_s",
     "kind": "seconds",
     "default": null,
     "house_key": "off_after_s"
    },
    {
     "key": "brightness",
     "kind": "brightness",
     "default": null,
     "house_key": "brightness"
    }
   ],
   "house_from": [
    "on_after_s",
    "off_after_s",
    "brightness"
   ]
  },
  "hallway_light": {
   "id": "hallway_light",
   "name": "Hallway light",
   "room": "Hallway",
   "on": true,
   "area_id": "hallway",
   "recipe_id": "motion_light",
   "old": "",
   "overrides": {},
   "names": {
    "binary_sensor.stairs_top": "Hallway Motion Sensor",
    "light.hallway_led": "Hallway LED"
   },
   "does": [
    {
     "text": "While",
     "cls": "w"
    },
    {
     "text": "Hallway Motion Sensor",
     "cls": "chip sn"
    },
    {
     "text": "sees someone →",
     "cls": "w"
    },
    {
     "text": "Hallway LED",
     "cls": "chip lt"
    },
    {
     "text": "by time of day · off after nobody for",
     "cls": "w"
    },
    {
     "text": "60 s",
     "cls": "chip num"
    }
   ],
   "hero": "On · 10 %",
   "hero_sub": "",
   "hero_cls": "",
   "facts": [],
   "log": [],
   "chart": null,
   "trip": null,
   "cdown": null,
   "steps": [
    {
     "kw": "WHEN",
     "kw_cls": "kw when",
     "parts": [
      {
       "text": "Hallway Motion Sensor",
       "cls": "chip sn"
      },
      {
       "text": "turns on",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false
    },
    {
     "kw": "BLOCK",
     "kw_cls": "kw blk",
     "parts": [
      {
       "text": "presence light",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false
    }
   ],
   "recipe_note": "Made from the Motion light recipe. Changing a step keeps your version and drops the form; the recipe stays in New automation.",
   "form": {
    "sensors": [
     "binary_sensor.stairs_top"
    ],
    "lights": {
     "day": {
      "regular": [],
      "dimmable": [
       "light.hallway_led"
      ]
     },
     "evening": {
      "regular": [],
      "dimmable": [
       "light.hallway_led"
      ]
     },
     "night": {
      "regular": [],
      "dimmable": [
       "light.hallway_led"
      ]
     }
    },
    "distance_sensors": [],
    "max_distance_m": null,
    "ranges": [],
    "pause_lights": null,
    "on_after_s": 0,
    "off_after_s": 60,
    "brightness": {
     "day": 70,
     "evening": 30,
     "night": 10
    }
   },
   "fields": [
    {
     "key": "sensors",
     "kind": "entities",
     "default": [],
     "house_key": null
    },
    {
     "key": "lights",
     "kind": "period_lights",
     "default": {
      "day": {
       "regular": [],
       "dimmable": []
      },
      "evening": {
       "regular": [],
       "dimmable": []
      },
      "night": {
       "regular": [],
       "dimmable": []
      }
     },
     "house_key": null
    },
    {
     "key": "distance_sensors",
     "kind": "entities",
     "default": [],
     "house_key": null
    },
    {
     "key": "max_distance_m",
     "kind": "metres",
     "default": null,
     "house_key": null
    },
    {
     "key": "ranges",
     "kind": "ranges",
     "default": [],
     "house_key": null
    },
    {
     "key": "pause_lights",
     "kind": "entities",
     "default": null,
     "house_key": null
    },
    {
     "key": "on_after_s",
     "kind": "seconds",
     "default": null,
     "house_key": "on_after_s"
    },
    {
     "key": "off_after_s",
     "kind": "seconds",
     "default": null,
     "house_key": "off_after_s"
    },
    {
     "key": "brightness",
     "kind": "brightness",
     "default": null,
     "house_key": "brightness"
    }
   ],
   "house_from": [
    "on_after_s",
    "off_after_s",
    "brightness"
   ]
  },
  "wardrobe_light": {
   "id": "wardrobe_light",
   "name": "Wardrobe light",
   "room": "Wardrobe",
   "on": true,
   "area_id": "wardrobe",
   "recipe_id": "motion_light",
   "old": "",
   "overrides": {},
   "names": {
    "binary_sensor.wardrobe": "Wardrobe Sensor",
    "light.wardrobe_led": "Wardrobe LED"
   },
   "does": [
    {
     "text": "While",
     "cls": "w"
    },
    {
     "text": "Wardrobe Sensor",
     "cls": "chip sn"
    },
    {
     "text": "sees someone →",
     "cls": "w"
    },
    {
     "text": "Wardrobe LED",
     "cls": "chip lt"
    },
    {
     "text": "by time of day · off after nobody for",
     "cls": "w"
    },
    {
     "text": "60 s",
     "cls": "chip num"
    }
   ],
   "hero": "Left off by hand at 00:58",
   "hero_sub": "back once empty for 60 s",
   "hero_cls": "",
   "facts": [],
   "log": [
    {
     "t": "00:58",
     "what": "Wardrobe LED turned off by hand",
     "why": "Left off until the wardrobe is empty for 60 s"
    }
   ],
   "chart": null,
   "trip": null,
   "cdown": null,
   "steps": [
    {
     "kw": "WHEN",
     "kw_cls": "kw when",
     "parts": [
      {
       "text": "Wardrobe Sensor",
       "cls": "chip sn"
      },
      {
       "text": "turns on",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false
    },
    {
     "kw": "BLOCK",
     "kw_cls": "kw blk",
     "parts": [
      {
       "text": "presence light",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false
    }
   ],
   "recipe_note": "Made from the Motion light recipe. Changing a step keeps your version and drops the form; the recipe stays in New automation.",
   "form": {
    "sensors": [
     "binary_sensor.wardrobe"
    ],
    "lights": {
     "day": {
      "regular": [],
      "dimmable": [
       "light.wardrobe_led"
      ]
     },
     "evening": {
      "regular": [],
      "dimmable": [
       "light.wardrobe_led"
      ]
     },
     "night": {
      "regular": [],
      "dimmable": [
       "light.wardrobe_led"
      ]
     }
    },
    "distance_sensors": [],
    "max_distance_m": null,
    "ranges": [],
    "pause_lights": null,
    "on_after_s": 0,
    "off_after_s": 60,
    "brightness": {
     "day": 75,
     "evening": 25,
     "night": 5
    }
   },
   "fields": [
    {
     "key": "sensors",
     "kind": "entities",
     "default": [],
     "house_key": null
    },
    {
     "key": "lights",
     "kind": "period_lights",
     "default": {
      "day": {
       "regular": [],
       "dimmable": []
      },
      "evening": {
       "regular": [],
       "dimmable": []
      },
      "night": {
       "regular": [],
       "dimmable": []
      }
     },
     "house_key": null
    },
    {
     "key": "distance_sensors",
     "kind": "entities",
     "default": [],
     "house_key": null
    },
    {
     "key": "max_distance_m",
     "kind": "metres",
     "default": null,
     "house_key": null
    },
    {
     "key": "ranges",
     "kind": "ranges",
     "default": [],
     "house_key": null
    },
    {
     "key": "pause_lights",
     "kind": "entities",
     "default": null,
     "house_key": null
    },
    {
     "key": "on_after_s",
     "kind": "seconds",
     "default": null,
     "house_key": "on_after_s"
    },
    {
     "key": "off_after_s",
     "kind": "seconds",
     "default": null,
     "house_key": "off_after_s"
    },
    {
     "key": "brightness",
     "kind": "brightness",
     "default": null,
     "house_key": "brightness"
    }
   ],
   "house_from": [
    "on_after_s",
    "off_after_s"
   ]
  },
  "gentle_curtains": {
   "id": "gentle_curtains",
   "name": "Gentle curtains",
   "room": "Living Room",
   "on": true,
   "area_id": "living_room",
   "recipe_id": "gentle_curtains",
   "old": "",
   "overrides": {},
   "names": {
    "cover.living_left": "Living Room Curtains Left",
    "cover.living_right": "Living Room Curtains Right"
   },
   "does": [
    {
     "text": "Living Room Curtains Left, Living Room Curtains Right",
     "cls": "chip lt"
    },
    {
     "text": "open over",
     "cls": "w"
    },
    {
     "text": "20 min",
     "cls": "chip num"
    },
    {
     "text": "in short moves, slow at first · close over",
     "cls": "w"
    },
    {
     "text": "10 min",
     "cls": "chip num"
    },
    {
     "text": "evenly",
     "cls": "w"
    }
   ],
   "hero": "Not moving",
   "hero_sub": "Opens over 20 min, slow start · closes over 10 min, even",
   "hero_cls": "",
   "facts": [],
   "log": [
    {
     "t": "Yesterday 07:30",
     "what": "Opened gently · 20 min",
     "why": "8 moves, slow start"
    }
   ],
   "chart": null,
   "trip": null,
   "cdown": null,
   "steps": [
    {
     "kw": "WHEN",
     "kw_cls": "kw when",
     "parts": [
      {
       "text": "a cover is asked to move",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false
    },
    {
     "kw": "BLOCK",
     "kw_cls": "kw blk",
     "parts": [
      {
       "text": "gentle move",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false
    },
    {
     "kw": "open",
     "kw_cls": "kw br",
     "parts": [
      {
       "text": "then",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": true
    },
    {
     "kw": "close",
     "kw_cls": "kw br",
     "parts": [
      {
       "text": "then",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": true
    }
   ],
   "recipe_note": "Made from the Gentle curtains recipe. Changing a step keeps your version and drops the form; the recipe stays in New automation.",
   "form": {
    "covers": [
     {
      "entity": "cover.living_left",
      "variant": "gentle"
     },
     {
      "entity": "cover.living_right",
      "variant": "gentle"
     }
    ],
    "open_min": 20,
    "open_curve": "slow_start",
    "close_min": 10,
    "close_curve": "even",
    "every_s": 150,
    "min_step": 5,
    "tilt_gentle": true,
    "scale": "open_is_100"
   },
   "fields": [
    {
     "key": "covers",
     "kind": "covers",
     "default": [],
     "house_key": null
    },
    {
     "key": "open_min",
     "kind": "number",
     "default": 20,
     "house_key": null
    },
    {
     "key": "open_curve",
     "kind": "curve",
     "default": "slow_start",
     "house_key": null
    },
    {
     "key": "close_min",
     "kind": "number",
     "default": 10,
     "house_key": null
    },
    {
     "key": "close_curve",
     "kind": "curve",
     "default": "even",
     "house_key": null
    },
    {
     "key": "every_s",
     "kind": "number",
     "default": 150,
     "house_key": null
    },
    {
     "key": "min_step",
     "kind": "number",
     "default": 5,
     "house_key": null
    },
    {
     "key": "tilt_gentle",
     "kind": "bool",
     "default": true,
     "house_key": null
    },
    {
     "key": "scale",
     "kind": "choice",
     "default": "open_is_100",
     "house_key": null
    }
   ],
   "house_from": []
  },
  "pantry_light": {
   "id": "pantry_light",
   "name": "Pantry light",
   "room": "Pantry",
   "on": false,
   "area_id": "pantry",
   "recipe_id": "motion_light",
   "old": "Pantry Light",
   "overrides": {},
   "names": {
    "binary_sensor.pantry": "Pantry Motion Sensor",
    "light.pantry": "Pantry Light"
   },
   "does": [
    {
     "text": "While",
     "cls": "w"
    },
    {
     "text": "Pantry Motion Sensor",
     "cls": "chip sn"
    },
    {
     "text": "sees someone →",
     "cls": "w"
    },
    {
     "text": "Pantry Light",
     "cls": "chip lt"
    },
    {
     "text": "on · off after nobody for",
     "cls": "w"
    },
    {
     "text": "20 s",
     "cls": "chip num"
    }
   ],
   "hero": "Off",
   "hero_sub": "",
   "hero_cls": "",
   "facts": [],
   "log": [],
   "chart": null,
   "trip": null,
   "cdown": null,
   "steps": [
    {
     "kw": "WHEN",
     "kw_cls": "kw when",
     "parts": [
      {
       "text": "Pantry Motion Sensor",
       "cls": "chip sn"
      },
      {
       "text": "turns on",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false
    },
    {
     "kw": "BLOCK",
     "kw_cls": "kw blk",
     "parts": [
      {
       "text": "presence light",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false
    }
   ],
   "recipe_note": "Made from the Motion light recipe. Changing a step keeps your version and drops the form; the recipe stays in New automation.",
   "form": {
    "sensors": [
     "binary_sensor.pantry"
    ],
    "lights": {
     "day": {
      "regular": [
       "light.pantry"
      ],
      "dimmable": []
     },
     "evening": {
      "regular": [
       "light.pantry"
      ],
      "dimmable": []
     },
     "night": {
      "regular": [
       "light.pantry"
      ],
      "dimmable": []
     }
    },
    "distance_sensors": [],
    "max_distance_m": null,
    "ranges": [],
    "pause_lights": null,
    "on_after_s": 0,
    "off_after_s": 20,
    "brightness": {
     "day": 70,
     "evening": 30,
     "night": 10
    }
   },
   "fields": [
    {
     "key": "sensors",
     "kind": "entities",
     "default": [],
     "house_key": null
    },
    {
     "key": "lights",
     "kind": "period_lights",
     "default": {
      "day": {
       "regular": [],
       "dimmable": []
      },
      "evening": {
       "regular": [],
       "dimmable": []
      },
      "night": {
       "regular": [],
       "dimmable": []
      }
     },
     "house_key": null
    },
    {
     "key": "distance_sensors",
     "kind": "entities",
     "default": [],
     "house_key": null
    },
    {
     "key": "max_distance_m",
     "kind": "metres",
     "default": null,
     "house_key": null
    },
    {
     "key": "ranges",
     "kind": "ranges",
     "default": [],
     "house_key": null
    },
    {
     "key": "pause_lights",
     "kind": "entities",
     "default": null,
     "house_key": null
    },
    {
     "key": "on_after_s",
     "kind": "seconds",
     "default": null,
     "house_key": "on_after_s"
    },
    {
     "key": "off_after_s",
     "kind": "seconds",
     "default": null,
     "house_key": "off_after_s"
    },
    {
     "key": "brightness",
     "kind": "brightness",
     "default": null,
     "house_key": "brightness"
    }
   ],
   "house_from": [
    "on_after_s",
    "brightness"
   ]
  },
  "silent_battery_sensors": {
   "id": "silent_battery_sensors",
   "name": "Silent battery sensors",
   "room": "House",
   "on": true,
   "area_id": null,
   "recipe_id": "watchdog",
   "old": "",
   "overrides": {},
   "names": {
    "sensor.room_1_temperature": "Room 1 Temp Sensor",
    "sensor.room_2_temperature": "Room 2 Temp Sensor",
    "sensor.room_3_temperature": "Room 3 Temp Sensor",
    "sensor.room_4_temperature": "Room 4 Temp Sensor",
    "sensor.room_5_temperature": "Room 5 Temp Sensor",
    "sensor.bath_humidity": "Bathroom Temp Sensor",
    "notify.phone": "Phone"
   },
   "does": [
    {
     "text": "6 sensors",
     "cls": "chip sn"
    },
    {
     "text": "silent for",
     "cls": "w"
    },
    {
     "text": "2 h",
     "cls": "chip num"
    },
    {
     "text": "→ tell",
     "cls": "w"
    },
    {
     "text": "Phone",
     "cls": "chip lt"
    }
   ],
   "hero": "All reporting",
   "hero_sub": "Watching 6 sensors · tells after 2 h",
   "hero_cls": "",
   "facts": [],
   "log": [
    {
     "t": "00:00",
     "what": "Bathroom Temp Sensor silent for 2 h",
     "why": "Told Phone"
    }
   ],
   "chart": null,
   "trip": null,
   "cdown": null,
   "steps": [
    {
     "kw": "WHEN",
     "kw_cls": "kw when",
     "parts": [
      {
       "text": "Room 1 Temp Sensor",
       "cls": "chip sn"
      },
      {
       "text": "changes",
       "cls": "w"
      },
      {
       "text": "· or",
       "cls": "w"
      },
      {
       "text": "Room 2 Temp Sensor",
       "cls": "chip sn"
      },
      {
       "text": "changes",
       "cls": "w"
      },
      {
       "text": "· or",
       "cls": "w"
      },
      {
       "text": "Room 3 Temp Sensor",
       "cls": "chip sn"
      },
      {
       "text": "changes",
       "cls": "w"
      },
      {
       "text": "· or",
       "cls": "w"
      },
      {
       "text": "Room 4 Temp Sensor",
       "cls": "chip sn"
      },
      {
       "text": "changes",
       "cls": "w"
      },
      {
       "text": "· or",
       "cls": "w"
      },
      {
       "text": "Room 5 Temp Sensor",
       "cls": "chip sn"
      },
      {
       "text": "changes",
       "cls": "w"
      },
      {
       "text": "· or",
       "cls": "w"
      },
      {
       "text": "Bathroom Temp Sensor",
       "cls": "chip sn"
      },
      {
       "text": "changes",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false
    },
    {
     "kw": "BLOCK",
     "kw_cls": "kw blk",
     "parts": [
      {
       "text": "watchdog",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false
    }
   ],
   "recipe_note": "Made from the Sensor watchdog recipe. Changing a step keeps your version and drops the form; the recipe stays in New automation.",
   "form": {
    "entities": [
     "sensor.room_1_temperature",
     "sensor.room_2_temperature",
     "sensor.room_3_temperature",
     "sensor.room_4_temperature",
     "sensor.room_5_temperature",
     "sensor.bath_humidity"
    ],
    "when": "silent",
    "for_min": 120,
    "title": "Zigbee sensor stopped reporting",
    "message": "{name} has been silent since {since}. Press the button on the device.",
    "phone_message": "Check the disconnected sensors",
    "notify_targets": [
     "notify.phone"
    ]
   },
   "fields": [
    {
     "key": "entities",
     "kind": "entities",
     "default": [],
     "house_key": null
    },
    {
     "key": "when",
     "kind": "choice",
     "default": "unavailable",
     "house_key": null
    },
    {
     "key": "for_min",
     "kind": "number",
     "default": 120,
     "house_key": null
    },
    {
     "key": "title",
     "kind": "text",
     "default": "Zigbee sensor stopped reporting",
     "house_key": null
    },
    {
     "key": "message",
     "kind": "text",
     "default": "{name} has been silent since {since}. Press the button on the device.",
     "house_key": null
    },
    {
     "key": "phone_message",
     "kind": "text",
     "default": "Check the disconnected sensors",
     "house_key": null
    },
    {
     "key": "notify_targets",
     "kind": "entities",
     "default": [
      "persistent"
     ],
     "house_key": null
    }
   ],
   "house_from": []
  },
  "washing_machine": {
   "id": "washing_machine",
   "name": "Washing machine",
   "room": "House",
   "on": true,
   "area_id": null,
   "recipe_id": "appliance",
   "old": "",
   "overrides": {},
   "names": {
    "sensor.washer_cycle": "Washing machine",
    "notify.phone": "Phone"
   },
   "does": [
    {
     "text": "Washing machine",
     "cls": "chip sn"
    },
    {
     "text": "finishes → tell",
     "cls": "w"
    },
    {
     "text": "Phone",
     "cls": "chip lt"
    },
    {
     "text": "time, energy and cost",
     "cls": "w"
    }
   ],
   "hero": "Not running",
   "hero_sub": "Tells you when a cycle starts or finishes",
   "hero_cls": "",
   "facts": [],
   "log": [
    {
     "t": "Yesterday 19:20",
     "what": "Washing machine finished",
     "why": "1 h 42 min · 0.9 kWh"
    }
   ],
   "chart": null,
   "trip": null,
   "cdown": null,
   "steps": [
    {
     "kw": "WHEN",
     "kw_cls": "kw when",
     "parts": [
      {
       "text": "Washing machine",
       "cls": "chip sn"
      },
      {
       "text": "becomes running",
       "cls": "w"
      },
      {
       "text": "· or",
       "cls": "w"
      },
      {
       "text": "Washing machine",
       "cls": "chip sn"
      },
      {
       "text": "becomes finished",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false
    },
    {
     "kw": "BLOCK",
     "kw_cls": "kw blk",
     "parts": [
      {
       "text": "appliance cycle",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false
    }
   ],
   "recipe_note": "Made from the Appliance finished recipe. Changing a step keeps your version and drops the form; the recipe stays in New automation.",
   "form": {
    "cycle_sensor": "sensor.washer_cycle",
    "appliance_name": "Washing machine",
    "emoji": "🧺",
    "currency": "UAH",
    "notify_targets": [
     "notify.phone"
    ],
    "notify_start": false,
    "notify_finish": true
   },
   "fields": [
    {
     "key": "cycle_sensor",
     "kind": "entity",
     "default": null,
     "house_key": null
    },
    {
     "key": "appliance_name",
     "kind": "text",
     "default": "",
     "house_key": null
    },
    {
     "key": "emoji",
     "kind": "text",
     "default": "🧺",
     "house_key": null
    },
    {
     "key": "currency",
     "kind": "text",
     "default": "UAH",
     "house_key": null
    },
    {
     "key": "notify_targets",
     "kind": "entities",
     "default": [],
     "house_key": null
    },
    {
     "key": "notify_start",
     "kind": "bool",
     "default": true,
     "house_key": null
    },
    {
     "key": "notify_finish",
     "kind": "bool",
     "default": true,
     "house_key": null
    }
   ],
   "house_from": []
  }
 },
 "recipes": [
  {
   "id": "appliance",
   "name": "Appliance finished",
   "tile": [
    {
     "text": "An appliance",
     "cls": "chip ph"
    },
    {
     "text": "finishes → tell",
     "cls": "w"
    },
    {
     "text": "someone",
     "cls": "chip ph"
    },
    {
     "text": "time, energy and cost",
     "cls": "w"
    }
   ],
   "fields": [
    {
     "key": "cycle_sensor",
     "kind": "entity",
     "default": null,
     "house_key": null
    },
    {
     "key": "appliance_name",
     "kind": "text",
     "default": "",
     "house_key": null
    },
    {
     "key": "emoji",
     "kind": "text",
     "default": "🧺",
     "house_key": null
    },
    {
     "key": "currency",
     "kind": "text",
     "default": "UAH",
     "house_key": null
    },
    {
     "key": "notify_targets",
     "kind": "entities",
     "default": [],
     "house_key": null
    },
    {
     "key": "notify_start",
     "kind": "bool",
     "default": true,
     "house_key": null
    },
    {
     "key": "notify_finish",
     "kind": "bool",
     "default": true,
     "house_key": null
    }
   ]
  },
  {
   "id": "fan",
   "name": "Fan",
   "tile": [
    {
     "text": "By hand, or when",
     "cls": "w"
    },
    {
     "text": "humidity",
     "cls": "chip ph"
    },
    {
     "text": "rises",
     "cls": "w"
    },
    {
     "text": "8 %",
     "cls": "chip num"
    },
    {
     "text": "within",
     "cls": "w"
    },
    {
     "text": "10 min",
     "cls": "chip num"
    },
    {
     "text": "→",
     "cls": "w"
    },
    {
     "text": "fan",
     "cls": "chip ph"
    },
    {
     "text": "on · off at",
     "cls": "w"
    },
    {
     "text": "+5 %",
     "cls": "chip num"
    },
    {
     "text": "above before, or",
     "cls": "w"
    },
    {
     "text": "15 min",
     "cls": "chip num"
    },
    {
     "text": "after",
     "cls": "w"
    },
    {
     "text": "the light",
     "cls": "chip ph"
    },
    {
     "text": "goes off",
     "cls": "w"
    }
   ],
   "fields": [
    {
     "key": "fan",
     "kind": "entity",
     "default": null,
     "house_key": null
    },
    {
     "key": "humidity",
     "kind": "entity",
     "default": null,
     "house_key": null
    },
    {
     "key": "light",
     "kind": "entity",
     "default": null,
     "house_key": null
    },
    {
     "key": "by_hand",
     "kind": "bool",
     "default": true,
     "house_key": null
    },
    {
     "key": "auto_rise_by",
     "kind": "percent",
     "default": 8,
     "house_key": null
    },
    {
     "key": "auto_within_s",
     "kind": "seconds",
     "default": 600,
     "house_key": null
    },
    {
     "key": "auto_level",
     "kind": "percent",
     "default": 75,
     "house_key": null
    },
    {
     "key": "margin",
     "kind": "percent",
     "default": 5,
     "house_key": null
    },
    {
     "key": "after_s",
     "kind": "seconds",
     "default": 900,
     "house_key": null
    },
    {
     "key": "max_s",
     "kind": "seconds",
     "default": 3600,
     "house_key": null
    },
    {
     "key": "handover_by",
     "kind": "percent",
     "default": null,
     "house_key": null
    },
    {
     "key": "handover_within_s",
     "kind": "seconds",
     "default": null,
     "house_key": null
    },
    {
     "key": "start_event",
     "kind": "trigger",
     "default": null,
     "house_key": null
    },
    {
     "key": "on_light_back",
     "kind": "choice",
     "default": "cancel",
     "house_key": null
    }
   ]
  },
  {
   "id": "gentle_curtains",
   "name": "Gentle curtains",
   "tile": [
    {
     "text": "curtains",
     "cls": "chip ph"
    },
    {
     "text": "open over",
     "cls": "w"
    },
    {
     "text": "20 min",
     "cls": "chip num"
    },
    {
     "text": "in short moves, slow at first · close over",
     "cls": "w"
    },
    {
     "text": "10 min",
     "cls": "chip num"
    }
   ],
   "fields": [
    {
     "key": "covers",
     "kind": "covers",
     "default": [],
     "house_key": null
    },
    {
     "key": "open_min",
     "kind": "number",
     "default": 20,
     "house_key": null
    },
    {
     "key": "open_curve",
     "kind": "curve",
     "default": "slow_start",
     "house_key": null
    },
    {
     "key": "close_min",
     "kind": "number",
     "default": 10,
     "house_key": null
    },
    {
     "key": "close_curve",
     "kind": "curve",
     "default": "even",
     "house_key": null
    },
    {
     "key": "every_s",
     "kind": "number",
     "default": 150,
     "house_key": null
    },
    {
     "key": "min_step",
     "kind": "number",
     "default": 5,
     "house_key": null
    },
    {
     "key": "tilt_gentle",
     "kind": "bool",
     "default": true,
     "house_key": null
    },
    {
     "key": "scale",
     "kind": "choice",
     "default": "open_is_100",
     "house_key": null
    }
   ]
  },
  {
   "id": "ha_start",
   "name": "After Home Assistant starts",
   "tile": [
    {
     "text": "Home Assistant starts → wait",
     "cls": "w"
    },
    {
     "text": "5 min",
     "cls": "chip num"
    },
    {
     "text": "→",
     "cls": "w"
    },
    {
     "text": "do something",
     "cls": "chip ph"
    }
   ],
   "fields": [
    {
     "key": "wait_min",
     "kind": "number",
     "default": 5,
     "house_key": null
    },
    {
     "key": "action",
     "kind": "action",
     "default": null,
     "house_key": null
    }
   ]
  },
  {
   "id": "motion_light",
   "name": "Motion light",
   "tile": [
    {
     "text": "While",
     "cls": "w"
    },
    {
     "text": "a sensor",
     "cls": "chip ph"
    },
    {
     "text": "sees someone →",
     "cls": "w"
    },
    {
     "text": "lights",
     "cls": "chip ph"
    },
    {
     "text": "by time of day · off after nobody for",
     "cls": "w"
    },
    {
     "text": "60 s",
     "cls": "chip num"
    }
   ],
   "fields": [
    {
     "key": "sensors",
     "kind": "entities",
     "default": [],
     "house_key": null
    },
    {
     "key": "lights",
     "kind": "period_lights",
     "default": {
      "day": {
       "regular": [],
       "dimmable": []
      },
      "evening": {
       "regular": [],
       "dimmable": []
      },
      "night": {
       "regular": [],
       "dimmable": []
      }
     },
     "house_key": null
    },
    {
     "key": "distance_sensors",
     "kind": "entities",
     "default": [],
     "house_key": null
    },
    {
     "key": "max_distance_m",
     "kind": "metres",
     "default": null,
     "house_key": null
    },
    {
     "key": "ranges",
     "kind": "ranges",
     "default": [],
     "house_key": null
    },
    {
     "key": "pause_lights",
     "kind": "entities",
     "default": null,
     "house_key": null
    },
    {
     "key": "on_after_s",
     "kind": "seconds",
     "default": null,
     "house_key": "on_after_s"
    },
    {
     "key": "off_after_s",
     "kind": "seconds",
     "default": null,
     "house_key": "off_after_s"
    },
    {
     "key": "brightness",
     "kind": "brightness",
     "default": null,
     "house_key": "brightness"
    }
   ]
  },
  {
   "id": "recovery",
   "name": "Power-cycle recovery",
   "tile": [
    {
     "text": "A device",
     "cls": "chip ph"
    },
    {
     "text": "looks stuck → power-cycle",
     "cls": "w"
    },
    {
     "text": "its plug",
     "cls": "chip ph"
    },
    {
     "text": "at most",
     "cls": "w"
    },
    {
     "text": "3 attempts",
     "cls": "chip num"
    }
   ],
   "fields": [
    {
     "key": "device_name",
     "kind": "text",
     "default": "",
     "house_key": null
    },
    {
     "key": "plug_switch",
     "kind": "entity",
     "default": null,
     "house_key": null
    },
    {
     "key": "power_sensor",
     "kind": "entity",
     "default": null,
     "house_key": null
    },
    {
     "key": "voltage_sensor",
     "kind": "entity",
     "default": null,
     "house_key": null
    },
    {
     "key": "protection_power",
     "kind": "number",
     "default": 0,
     "house_key": null
    },
    {
     "key": "confirm_min",
     "kind": "number",
     "default": 5,
     "house_key": null
    },
    {
     "key": "min_voltage",
     "kind": "number",
     "default": 207,
     "house_key": null
    },
    {
     "key": "max_voltage",
     "kind": "number",
     "default": 253,
     "house_key": null
    },
    {
     "key": "auto_recovery",
     "kind": "bool",
     "default": false,
     "house_key": null
    },
    {
     "key": "off_s",
     "kind": "number",
     "default": 15,
     "house_key": null
    },
    {
     "key": "settle_min",
     "kind": "number",
     "default": 3,
     "house_key": null
    },
    {
     "key": "max_attempts",
     "kind": "number",
     "default": 3,
     "house_key": null
    },
    {
     "key": "reset_after_h",
     "kind": "number",
     "default": 24,
     "house_key": null
    },
    {
     "key": "notify_targets",
     "kind": "entities",
     "default": [],
     "house_key": null
    },
    {
     "key": "notify_recovered",
     "kind": "bool",
     "default": false,
     "house_key": null
    },
    {
     "key": "in_progress_entity",
     "kind": "entity",
     "default": null,
     "house_key": null
    }
   ]
  },
  {
   "id": "staircase",
   "name": "Staircase",
   "tile": [
    {
     "text": "Evening and night:",
     "cls": "w"
    },
    {
     "text": "bottom sensor",
     "cls": "chip ph"
    },
    {
     "text": "or",
     "cls": "w"
    },
    {
     "text": "top sensor",
     "cls": "chip ph"
    },
    {
     "text": "→",
     "cls": "w"
    },
    {
     "text": "stair lights",
     "cls": "chip ph"
    },
    {
     "text": "on · going down also",
     "cls": "w"
    },
    {
     "text": "a light below",
     "cls": "chip ph"
    },
    {
     "text": "for",
     "cls": "w"
    },
    {
     "text": "3 min",
     "cls": "chip num"
    }
   ],
   "fields": [
    {
     "key": "bottom",
     "kind": "entity",
     "default": null,
     "house_key": null
    },
    {
     "key": "top",
     "kind": "entity",
     "default": null,
     "house_key": null
    },
    {
     "key": "bottom_distance",
     "kind": "entity",
     "default": null,
     "house_key": null
    },
    {
     "key": "max_m",
     "kind": "metres",
     "default": 2.6,
     "house_key": null
    },
    {
     "key": "window_s",
     "kind": "seconds",
     "default": 30,
     "house_key": null
    },
    {
     "key": "lights",
     "kind": "entities",
     "default": [],
     "house_key": null
    },
    {
     "key": "evening_pct",
     "kind": "percent",
     "default": null,
     "house_key": "brightness.evening"
    },
    {
     "key": "night_pct",
     "kind": "percent",
     "default": null,
     "house_key": "brightness.night"
    },
    {
     "key": "off_after_s",
     "kind": "seconds",
     "default": 10,
     "house_key": null
    },
    {
     "key": "one_end_s",
     "kind": "seconds",
     "default": 20,
     "house_key": null
    },
    {
     "key": "down_lights",
     "kind": "entities",
     "default": [],
     "house_key": null
    },
    {
     "key": "down_evening_pct",
     "kind": "percent",
     "default": 60,
     "house_key": null
    },
    {
     "key": "down_night_pct",
     "kind": "percent",
     "default": 40,
     "house_key": null
    },
    {
     "key": "down_for_s",
     "kind": "seconds",
     "default": 180,
     "house_key": null
    },
    {
     "key": "keep_on_while",
     "kind": "entity",
     "default": null,
     "house_key": null
    }
   ]
  },
  {
   "id": "tariff",
   "name": "Tariff sync",
   "tile": [
    {
     "text": "A tariff",
     "cls": "chip ph"
    },
    {
     "text": "on →",
     "cls": "w"
    },
    {
     "text": "night",
     "cls": "chip num"
    },
    {
     "text": "off →",
     "cls": "w"
    },
    {
     "text": "day",
     "cls": "chip num"
    },
    {
     "text": "·",
     "cls": "w"
    },
    {
     "text": "selects",
     "cls": "chip ph"
    }
   ],
   "fields": [
    {
     "key": "source",
     "kind": "entity",
     "default": null,
     "house_key": null
    },
    {
     "key": "selects",
     "kind": "entities",
     "default": [],
     "house_key": null
    },
    {
     "key": "on_option",
     "kind": "text",
     "default": "night",
     "house_key": null
    },
    {
     "key": "off_option",
     "kind": "text",
     "default": "day",
     "house_key": null
    },
    {
     "key": "at_start",
     "kind": "bool",
     "default": true,
     "house_key": null
    }
   ]
  },
  {
   "id": "wall_switch",
   "name": "Wall switch",
   "tile": [
    {
     "text": "Each button of",
     "cls": "w"
    },
    {
     "text": "a switch",
     "cls": "chip ph"
    },
    {
     "text": "→ toggle, on, off or brightness steps for",
     "cls": "w"
    },
    {
     "text": "lights",
     "cls": "chip ph"
    }
   ],
   "fields": [
    {
     "key": "devices",
     "kind": "switches",
     "default": [],
     "house_key": null
    },
    {
     "key": "buttons",
     "kind": "buttons",
     "default": {},
     "house_key": null
    },
    {
     "key": "steps",
     "kind": "steps",
     "default": null,
     "house_key": "steps"
    },
    {
     "key": "start_low",
     "kind": "start_low",
     "default": null,
     "house_key": "start_low"
    },
    {
     "key": "lights",
     "kind": "light_settings",
     "default": {},
     "house_key": null
    }
   ]
  },
  {
   "id": "watchdog",
   "name": "Sensor watchdog",
   "tile": [
    {
     "text": "A sensor",
     "cls": "chip ph"
    },
    {
     "text": "unavailable for",
     "cls": "w"
    },
    {
     "text": "2 h",
     "cls": "chip num"
    },
    {
     "text": "→ tell",
     "cls": "w"
    },
    {
     "text": "someone",
     "cls": "chip ph"
    }
   ],
   "fields": [
    {
     "key": "entities",
     "kind": "entities",
     "default": [],
     "house_key": null
    },
    {
     "key": "when",
     "kind": "choice",
     "default": "unavailable",
     "house_key": null
    },
    {
     "key": "for_min",
     "kind": "number",
     "default": 120,
     "house_key": null
    },
    {
     "key": "title",
     "kind": "text",
     "default": "Zigbee sensor stopped reporting",
     "house_key": null
    },
    {
     "key": "message",
     "kind": "text",
     "default": "{name} has been silent since {since}. Press the button on the device.",
     "house_key": null
    },
    {
     "key": "phone_message",
     "kind": "text",
     "default": "Check the disconnected sensors",
     "house_key": null
    },
    {
     "key": "notify_targets",
     "kind": "entities",
     "default": [
      "persistent"
     ],
     "house_key": null
    }
   ]
  }
 ],
 "candidates": {
  "light": {
   "entities": [
    {
     "entity_id": "light.bath_ceiling",
     "name": "Bathroom Ceiling Light",
     "area": "bathroom"
    },
    {
     "entity_id": "light.bath_led",
     "name": "Bathroom LED",
     "area": "bathroom"
    },
    {
     "entity_id": "light.hallway_led",
     "name": "Hallway LED",
     "area": "hallway"
    },
    {
     "entity_id": "light.handrail_led",
     "name": "Handrail LED",
     "area": "staircase"
    },
    {
     "entity_id": "light.kitchen_led",
     "name": "Kitchen LED",
     "area": "kitchen"
    },
    {
     "entity_id": "light.kitchen_sink_led",
     "name": "Kitchen Sink LED",
     "area": "kitchen"
    },
    {
     "entity_id": "light.mirror_led",
     "name": "Mirror LED",
     "area": "bathroom"
    },
    {
     "entity_id": "light.pantry",
     "name": "Pantry Light",
     "area": "pantry"
    },
    {
     "entity_id": "light.staircase_led",
     "name": "Staircase LED",
     "area": "staircase"
    },
    {
     "entity_id": "light.toilet_led",
     "name": "Toilet LED",
     "area": "toilet"
    },
    {
     "entity_id": "light.wardrobe_led",
     "name": "Wardrobe LED",
     "area": "wardrobe"
    }
   ],
   "areas": [
    {
     "area_id": "bathroom",
     "name": "Bathroom"
    },
    {
     "area_id": "entryway",
     "name": "Entryway"
    },
    {
     "area_id": "hallway",
     "name": "Hallway"
    },
    {
     "area_id": "kitchen",
     "name": "Kitchen"
    },
    {
     "area_id": "living_room",
     "name": "Living Room"
    },
    {
     "area_id": "pantry",
     "name": "Pantry"
    },
    {
     "area_id": "staircase",
     "name": "Staircase"
    },
    {
     "area_id": "toilet",
     "name": "Toilet"
    },
    {
     "area_id": "wardrobe",
     "name": "Wardrobe"
    }
   ],
   "devices": []
  },
  "presence": {
   "entities": [
    {
     "entity_id": "binary_sensor.entryway",
     "name": "Entryway Motion Sensor",
     "area": "entryway"
    },
    {
     "entity_id": "binary_sensor.pantry",
     "name": "Pantry Motion Sensor",
     "area": "pantry"
    },
    {
     "entity_id": "binary_sensor.stairs_bottom",
     "name": "Staircase Down Motion Sensor",
     "area": "staircase"
    },
    {
     "entity_id": "binary_sensor.stairs_top",
     "name": "Hallway Motion Sensor",
     "area": "staircase"
    },
    {
     "entity_id": "binary_sensor.toilet",
     "name": "Toilet Presence Sensor",
     "area": "toilet"
    },
    {
     "entity_id": "binary_sensor.wardrobe",
     "name": "Wardrobe Sensor",
     "area": "wardrobe"
    }
   ],
   "areas": [
    {
     "area_id": "bathroom",
     "name": "Bathroom"
    },
    {
     "area_id": "entryway",
     "name": "Entryway"
    },
    {
     "area_id": "hallway",
     "name": "Hallway"
    },
    {
     "area_id": "kitchen",
     "name": "Kitchen"
    },
    {
     "area_id": "living_room",
     "name": "Living Room"
    },
    {
     "area_id": "pantry",
     "name": "Pantry"
    },
    {
     "area_id": "staircase",
     "name": "Staircase"
    },
    {
     "area_id": "toilet",
     "name": "Toilet"
    },
    {
     "area_id": "wardrobe",
     "name": "Wardrobe"
    }
   ],
   "devices": []
  },
  "distance": {
   "entities": [
    {
     "entity_id": "sensor.bath_humidity",
     "name": "Bathroom Temp Sensor",
     "area": "bathroom"
    },
    {
     "entity_id": "sensor.room_1_temperature",
     "name": "Room 1 Temp Sensor",
     "area": null
    },
    {
     "entity_id": "sensor.room_2_temperature",
     "name": "Room 2 Temp Sensor",
     "area": null
    },
    {
     "entity_id": "sensor.room_3_temperature",
     "name": "Room 3 Temp Sensor",
     "area": null
    },
    {
     "entity_id": "sensor.room_4_temperature",
     "name": "Room 4 Temp Sensor",
     "area": null
    },
    {
     "entity_id": "sensor.room_5_temperature",
     "name": "Room 5 Temp Sensor",
     "area": null
    },
    {
     "entity_id": "sensor.stairs_bottom_distance",
     "name": "Staircase Down Distance",
     "area": "staircase"
    },
    {
     "entity_id": "sensor.washer_cycle",
     "name": "Washing machine",
     "area": null
    }
   ],
   "areas": [
    {
     "area_id": "bathroom",
     "name": "Bathroom"
    },
    {
     "area_id": "entryway",
     "name": "Entryway"
    },
    {
     "area_id": "hallway",
     "name": "Hallway"
    },
    {
     "area_id": "kitchen",
     "name": "Kitchen"
    },
    {
     "area_id": "living_room",
     "name": "Living Room"
    },
    {
     "area_id": "pantry",
     "name": "Pantry"
    },
    {
     "area_id": "staircase",
     "name": "Staircase"
    },
    {
     "area_id": "toilet",
     "name": "Toilet"
    },
    {
     "area_id": "wardrobe",
     "name": "Wardrobe"
    }
   ],
   "devices": []
  },
  "humidity": {
   "entities": [
    {
     "entity_id": "sensor.bath_humidity",
     "name": "Bathroom Temp Sensor",
     "area": "bathroom"
    },
    {
     "entity_id": "sensor.room_1_temperature",
     "name": "Room 1 Temp Sensor",
     "area": null
    },
    {
     "entity_id": "sensor.room_2_temperature",
     "name": "Room 2 Temp Sensor",
     "area": null
    },
    {
     "entity_id": "sensor.room_3_temperature",
     "name": "Room 3 Temp Sensor",
     "area": null
    },
    {
     "entity_id": "sensor.room_4_temperature",
     "name": "Room 4 Temp Sensor",
     "area": null
    },
    {
     "entity_id": "sensor.room_5_temperature",
     "name": "Room 5 Temp Sensor",
     "area": null
    },
    {
     "entity_id": "sensor.stairs_bottom_distance",
     "name": "Staircase Down Distance",
     "area": "staircase"
    },
    {
     "entity_id": "sensor.washer_cycle",
     "name": "Washing machine",
     "area": null
    }
   ],
   "areas": [
    {
     "area_id": "bathroom",
     "name": "Bathroom"
    },
    {
     "area_id": "entryway",
     "name": "Entryway"
    },
    {
     "area_id": "hallway",
     "name": "Hallway"
    },
    {
     "area_id": "kitchen",
     "name": "Kitchen"
    },
    {
     "area_id": "living_room",
     "name": "Living Room"
    },
    {
     "area_id": "pantry",
     "name": "Pantry"
    },
    {
     "area_id": "staircase",
     "name": "Staircase"
    },
    {
     "area_id": "toilet",
     "name": "Toilet"
    },
    {
     "area_id": "wardrobe",
     "name": "Wardrobe"
    }
   ],
   "devices": []
  },
  "fan": {
   "entities": [
    {
     "entity_id": "switch.bath_fan",
     "name": "Bathroom fan",
     "area": "bathroom"
    },
    {
     "entity_id": "switch.toilet_fan",
     "name": "Toilet fan",
     "area": "toilet"
    }
   ],
   "areas": [
    {
     "area_id": "bathroom",
     "name": "Bathroom"
    },
    {
     "area_id": "entryway",
     "name": "Entryway"
    },
    {
     "area_id": "hallway",
     "name": "Hallway"
    },
    {
     "area_id": "kitchen",
     "name": "Kitchen"
    },
    {
     "area_id": "living_room",
     "name": "Living Room"
    },
    {
     "area_id": "pantry",
     "name": "Pantry"
    },
    {
     "area_id": "staircase",
     "name": "Staircase"
    },
    {
     "area_id": "toilet",
     "name": "Toilet"
    },
    {
     "area_id": "wardrobe",
     "name": "Wardrobe"
    }
   ],
   "devices": []
  },
  "plug": {
   "entities": [
    {
     "entity_id": "switch.bath_fan",
     "name": "Bathroom fan",
     "area": "bathroom"
    },
    {
     "entity_id": "switch.toilet_fan",
     "name": "Toilet fan",
     "area": "toilet"
    }
   ],
   "areas": [
    {
     "area_id": "bathroom",
     "name": "Bathroom"
    },
    {
     "area_id": "entryway",
     "name": "Entryway"
    },
    {
     "area_id": "hallway",
     "name": "Hallway"
    },
    {
     "area_id": "kitchen",
     "name": "Kitchen"
    },
    {
     "area_id": "living_room",
     "name": "Living Room"
    },
    {
     "area_id": "pantry",
     "name": "Pantry"
    },
    {
     "area_id": "staircase",
     "name": "Staircase"
    },
    {
     "area_id": "toilet",
     "name": "Toilet"
    },
    {
     "area_id": "wardrobe",
     "name": "Wardrobe"
    }
   ],
   "devices": []
  },
  "cover": {
   "entities": [
    {
     "entity_id": "cover.living_left",
     "name": "Living Room Curtains Left",
     "area": "living_room"
    },
    {
     "entity_id": "cover.living_right",
     "name": "Living Room Curtains Right",
     "area": "living_room"
    }
   ],
   "areas": [
    {
     "area_id": "bathroom",
     "name": "Bathroom"
    },
    {
     "area_id": "entryway",
     "name": "Entryway"
    },
    {
     "area_id": "hallway",
     "name": "Hallway"
    },
    {
     "area_id": "kitchen",
     "name": "Kitchen"
    },
    {
     "area_id": "living_room",
     "name": "Living Room"
    },
    {
     "area_id": "pantry",
     "name": "Pantry"
    },
    {
     "area_id": "staircase",
     "name": "Staircase"
    },
    {
     "area_id": "toilet",
     "name": "Toilet"
    },
    {
     "area_id": "wardrobe",
     "name": "Wardrobe"
    }
   ],
   "devices": []
  },
  "select": {
   "entities": [],
   "areas": [
    {
     "area_id": "bathroom",
     "name": "Bathroom"
    },
    {
     "area_id": "entryway",
     "name": "Entryway"
    },
    {
     "area_id": "hallway",
     "name": "Hallway"
    },
    {
     "area_id": "kitchen",
     "name": "Kitchen"
    },
    {
     "area_id": "living_room",
     "name": "Living Room"
    },
    {
     "area_id": "pantry",
     "name": "Pantry"
    },
    {
     "area_id": "staircase",
     "name": "Staircase"
    },
    {
     "area_id": "toilet",
     "name": "Toilet"
    },
    {
     "area_id": "wardrobe",
     "name": "Wardrobe"
    }
   ],
   "devices": []
  },
  "notify": {
   "entities": [
    {
     "entity_id": "notify.phone",
     "name": "Phone",
     "area": null
    }
   ],
   "areas": [
    {
     "area_id": "bathroom",
     "name": "Bathroom"
    },
    {
     "area_id": "entryway",
     "name": "Entryway"
    },
    {
     "area_id": "hallway",
     "name": "Hallway"
    },
    {
     "area_id": "kitchen",
     "name": "Kitchen"
    },
    {
     "area_id": "living_room",
     "name": "Living Room"
    },
    {
     "area_id": "pantry",
     "name": "Pantry"
    },
    {
     "area_id": "staircase",
     "name": "Staircase"
    },
    {
     "area_id": "toilet",
     "name": "Toilet"
    },
    {
     "area_id": "wardrobe",
     "name": "Wardrobe"
    }
   ],
   "devices": []
  },
  "sensor": {
   "entities": [
    {
     "entity_id": "binary_sensor.entryway",
     "name": "Entryway Motion Sensor",
     "area": "entryway"
    },
    {
     "entity_id": "binary_sensor.pantry",
     "name": "Pantry Motion Sensor",
     "area": "pantry"
    },
    {
     "entity_id": "binary_sensor.stairs_bottom",
     "name": "Staircase Down Motion Sensor",
     "area": "staircase"
    },
    {
     "entity_id": "binary_sensor.stairs_top",
     "name": "Hallway Motion Sensor",
     "area": "staircase"
    },
    {
     "entity_id": "binary_sensor.toilet",
     "name": "Toilet Presence Sensor",
     "area": "toilet"
    },
    {
     "entity_id": "binary_sensor.wardrobe",
     "name": "Wardrobe Sensor",
     "area": "wardrobe"
    },
    {
     "entity_id": "sensor.bath_humidity",
     "name": "Bathroom Temp Sensor",
     "area": "bathroom"
    },
    {
     "entity_id": "sensor.room_1_temperature",
     "name": "Room 1 Temp Sensor",
     "area": null
    },
    {
     "entity_id": "sensor.room_2_temperature",
     "name": "Room 2 Temp Sensor",
     "area": null
    },
    {
     "entity_id": "sensor.room_3_temperature",
     "name": "Room 3 Temp Sensor",
     "area": null
    },
    {
     "entity_id": "sensor.room_4_temperature",
     "name": "Room 4 Temp Sensor",
     "area": null
    },
    {
     "entity_id": "sensor.room_5_temperature",
     "name": "Room 5 Temp Sensor",
     "area": null
    },
    {
     "entity_id": "sensor.stairs_bottom_distance",
     "name": "Staircase Down Distance",
     "area": "staircase"
    },
    {
     "entity_id": "sensor.washer_cycle",
     "name": "Washing machine",
     "area": null
    }
   ],
   "areas": [
    {
     "area_id": "bathroom",
     "name": "Bathroom"
    },
    {
     "area_id": "entryway",
     "name": "Entryway"
    },
    {
     "area_id": "hallway",
     "name": "Hallway"
    },
    {
     "area_id": "kitchen",
     "name": "Kitchen"
    },
    {
     "area_id": "living_room",
     "name": "Living Room"
    },
    {
     "area_id": "pantry",
     "name": "Pantry"
    },
    {
     "area_id": "staircase",
     "name": "Staircase"
    },
    {
     "area_id": "toilet",
     "name": "Toilet"
    },
    {
     "area_id": "wardrobe",
     "name": "Wardrobe"
    }
   ],
   "devices": []
  },
  "power": {
   "entities": [
    {
     "entity_id": "sensor.bath_humidity",
     "name": "Bathroom Temp Sensor",
     "area": "bathroom"
    },
    {
     "entity_id": "sensor.room_1_temperature",
     "name": "Room 1 Temp Sensor",
     "area": null
    },
    {
     "entity_id": "sensor.room_2_temperature",
     "name": "Room 2 Temp Sensor",
     "area": null
    },
    {
     "entity_id": "sensor.room_3_temperature",
     "name": "Room 3 Temp Sensor",
     "area": null
    },
    {
     "entity_id": "sensor.room_4_temperature",
     "name": "Room 4 Temp Sensor",
     "area": null
    },
    {
     "entity_id": "sensor.room_5_temperature",
     "name": "Room 5 Temp Sensor",
     "area": null
    },
    {
     "entity_id": "sensor.stairs_bottom_distance",
     "name": "Staircase Down Distance",
     "area": "staircase"
    },
    {
     "entity_id": "sensor.washer_cycle",
     "name": "Washing machine",
     "area": null
    }
   ],
   "areas": [
    {
     "area_id": "bathroom",
     "name": "Bathroom"
    },
    {
     "area_id": "entryway",
     "name": "Entryway"
    },
    {
     "area_id": "hallway",
     "name": "Hallway"
    },
    {
     "area_id": "kitchen",
     "name": "Kitchen"
    },
    {
     "area_id": "living_room",
     "name": "Living Room"
    },
    {
     "area_id": "pantry",
     "name": "Pantry"
    },
    {
     "area_id": "staircase",
     "name": "Staircase"
    },
    {
     "area_id": "toilet",
     "name": "Toilet"
    },
    {
     "area_id": "wardrobe",
     "name": "Wardrobe"
    }
   ],
   "devices": []
  },
  "voltage": {
   "entities": [
    {
     "entity_id": "sensor.bath_humidity",
     "name": "Bathroom Temp Sensor",
     "area": "bathroom"
    },
    {
     "entity_id": "sensor.room_1_temperature",
     "name": "Room 1 Temp Sensor",
     "area": null
    },
    {
     "entity_id": "sensor.room_2_temperature",
     "name": "Room 2 Temp Sensor",
     "area": null
    },
    {
     "entity_id": "sensor.room_3_temperature",
     "name": "Room 3 Temp Sensor",
     "area": null
    },
    {
     "entity_id": "sensor.room_4_temperature",
     "name": "Room 4 Temp Sensor",
     "area": null
    },
    {
     "entity_id": "sensor.room_5_temperature",
     "name": "Room 5 Temp Sensor",
     "area": null
    },
    {
     "entity_id": "sensor.stairs_bottom_distance",
     "name": "Staircase Down Distance",
     "area": "staircase"
    },
    {
     "entity_id": "sensor.washer_cycle",
     "name": "Washing machine",
     "area": null
    }
   ],
   "areas": [
    {
     "area_id": "bathroom",
     "name": "Bathroom"
    },
    {
     "area_id": "entryway",
     "name": "Entryway"
    },
    {
     "area_id": "hallway",
     "name": "Hallway"
    },
    {
     "area_id": "kitchen",
     "name": "Kitchen"
    },
    {
     "area_id": "living_room",
     "name": "Living Room"
    },
    {
     "area_id": "pantry",
     "name": "Pantry"
    },
    {
     "area_id": "staircase",
     "name": "Staircase"
    },
    {
     "area_id": "toilet",
     "name": "Toilet"
    },
    {
     "area_id": "wardrobe",
     "name": "Wardrobe"
    }
   ],
   "devices": []
  },
  "switch": {
   "entities": [],
   "areas": [
    {
     "area_id": "bathroom",
     "name": "Bathroom"
    },
    {
     "area_id": "entryway",
     "name": "Entryway"
    },
    {
     "area_id": "hallway",
     "name": "Hallway"
    },
    {
     "area_id": "kitchen",
     "name": "Kitchen"
    },
    {
     "area_id": "living_room",
     "name": "Living Room"
    },
    {
     "area_id": "pantry",
     "name": "Pantry"
    },
    {
     "area_id": "staircase",
     "name": "Staircase"
    },
    {
     "area_id": "toilet",
     "name": "Toilet"
    },
    {
     "area_id": "wardrobe",
     "name": "Wardrobe"
    }
   ],
   "devices": [
    {
     "device_id": "dev1",
     "name": "Staircase Down Switch",
     "topic": "zigbee2mqtt/Staircase Down Switch/action",
     "area": "staircase"
    },
    {
     "device_id": "dev2",
     "name": "Bathroom Inside Switch",
     "topic": "zigbee2mqtt/Bathroom Inside Switch/action",
     "area": "bathroom"
    }
   ]
  }
 },
 "buttons": {
  "dev1": {
   "topic": "zigbee2mqtt/Staircase Down Switch/action",
   "buttons": [
    {
     "button": "Top left",
     "click": "single",
     "payload": "top_left_single",
     "label": "Top left · single"
    },
    {
     "button": "Top left",
     "click": "double",
     "payload": "top_left_double",
     "label": "Top left · double"
    },
    {
     "button": "Top right",
     "click": "single",
     "payload": "top_right_single",
     "label": "Top right · single"
    },
    {
     "button": "Top right",
     "click": "double",
     "payload": "top_right_double",
     "label": "Top right · double"
    },
    {
     "button": "Bottom left",
     "click": "single",
     "payload": "bottom_left_single",
     "label": "Bottom left · single"
    },
    {
     "button": "Bottom left",
     "click": "double",
     "payload": "bottom_left_double",
     "label": "Bottom left · double"
    },
    {
     "button": "Bottom right",
     "click": "single",
     "payload": "bottom_right_single",
     "label": "Bottom right · single"
    },
    {
     "button": "Bottom right",
     "click": "double",
     "payload": "bottom_right_double",
     "label": "Bottom right · double"
    }
   ]
  },
  "dev2": {
   "topic": "zigbee2mqtt/Bathroom Inside Switch/action",
   "buttons": [
    {
     "button": "Top",
     "click": "single",
     "payload": "top_single",
     "label": "Top · single"
    },
    {
     "button": "Top",
     "click": "double",
     "payload": "top_double",
     "label": "Top · double"
    },
    {
     "button": "Bottom",
     "click": "single",
     "payload": "bottom_single",
     "label": "Bottom · single"
    },
    {
     "button": "Bottom",
     "click": "double",
     "payload": "bottom_double",
     "label": "Bottom · double"
    },
    {
     "button": "Right",
     "click": "single",
     "payload": "right_single",
     "label": "Right · single"
    },
    {
     "button": "Right",
     "click": "double",
     "payload": "right_double",
     "label": "Right · double"
    }
   ]
  }
 },
 "house": {
  "house": {
   "day": {
    "kind": "sunrise",
    "time": "00:00",
    "offset_min": 0
   },
   "evening": {
    "kind": "sunset",
    "time": "00:00",
    "offset_min": 0
   },
   "night": {
    "kind": "fixed",
    "time": "23:00",
    "offset_min": 0
   },
   "brightness": {
    "day": 70,
    "evening": 30,
    "night": 10
   },
   "on_after_s": 0,
   "off_after_s": 60,
   "pause": true,
   "pause_s": 60,
   "guard": true,
   "guard_min": 20,
   "steps": [
    5,
    25,
    50,
    75,
    100
   ],
   "start_low": {
    "evening": false,
    "night": true
   }
  },
  "lights": {
   "light.kitchen_led": {
    "steps": [
     10,
     50,
     100
    ]
   }
  }
 }
};
(() => {
  const F = window.RW_FIXTURE;
  const data = window.PREVIEW_PROBLEMS === "None" ? { ...F.data, problems: F.no_problems } : F.data;
  window.PREVIEW_CALLS = [];
  const answers = {
    "roomwise/automation/get": (m) => F.details[m.automation_id],
    "roomwise/automation/quick": () => ({ ok: true }),
    "roomwise/automation/enable": () => ({ ok: true }),
    "roomwise/automation/disable": () => ({ ok: true }),
    "roomwise/automation/save": () => ({ ok: true }),
    "roomwise/automation/create": (m) => ({ id: String(m.name).toLowerCase().replace(/[^a-z0-9]+/g, "_") }),
    "roomwise/recipes": () => ({ tiles: F.recipes }),
    "roomwise/candidates": (m) => F.candidates[m.role],
    "roomwise/house/get": () => F.house,
    "roomwise/house/save": () => ({ ok: true }),
    "roomwise/lights/save": () => ({ ok: true }),
    "roomwise/switch/buttons": (m) => F.buttons[m.device_id],
  };
  window.PREVIEW_HASS = {
    language: "en", themes: { darkMode: true }, user: { is_admin: true },
    config: { time_zone: "Europe/Kyiv" },
    connection: { subscribeMessage: async (cb, msg) => {
      // switch/listen: a press on the wall a moment after the screen opens
      if (msg.type === "roomwise/switch/listen") { window.PREVIEW_CALLS.push(msg); setTimeout(() => cb({ button: "Top right", click: "single", at: "2026-12-10T23:10:00+00:00" }), 300); return () => {}; }
      window.__push = (patch) => cb({ ...data, ...(patch || {}) }); setTimeout(() => cb(data), 0); return () => {}; } },
    callWS: async (msg) => { window.PREVIEW_CALLS.push(msg); const a = answers[msg.type]; return typeof a === "function" ? a(msg) : a ?? {}; },
  };
})();
