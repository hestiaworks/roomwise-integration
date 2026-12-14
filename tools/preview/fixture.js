// A stand-in Home Assistant for tools/preview/preview.mjs. The data below is written by
// tools/preview/make_fixture.py with view.py from a made-up house; do not edit it by hand.
// window.PREVIEW_PROBLEMS = "None" leaves the problems out.
window.RW_FIXTURE = {
 "activity": {
  "key": {
   "days": [
    {
     "day": "Today",
     "rows": [
      {
       "t": "01:09",
       "what": "Staircase · going down (5.5 s, 2.4 m)",
       "why": "Stairs 10 %, Kitchen LED 40 % for 3 min",
       "src": "Staircase",
       "sentence": "Someone came down the stairs: the top sensor saw them first, the bottom one 5.5 s later and 2.4 m away. It’s night, so the stairs and handrail went to 10 % and the Kitchen LED to 40 % for 3 min. Nobody is in the entryway, so it won’t stay on longer.",
       "chain": [
        {
         "cls": "sensor",
         "name": "Hallway Motion Sensor",
         "sub": "01:09:12 · top"
        },
        {
         "cls": "sensor",
         "name": "Staircase Down Motion Sensor",
         "sub": "01:09:18 · 2.4 m"
        },
        {
         "cls": "blk",
         "name": "Direction: down",
         "sub": "5.5 s, within 30 s"
        },
        {
         "cls": "cond",
         "name": "Night",
         "sub": "from 23:00"
        },
        {
         "cls": "light",
         "name": "Kitchen LED 40 %",
         "sub": "until 01:12"
        }
       ]
      },
      {
       "t": "01:04",
       "what": "Toilet LED turned off by hand",
       "why": "Toilet fan clears the air · off at 01:19",
       "src": "Toilet",
       "sentence": "The fan was turned on by hand and the humidity didn’t rise, so it is clearing the air. The Toilet LED going off at 01:04 started its 15 min countdown; the light coming back on would make it wait.",
       "chain": [
        {
         "cls": "light",
         "name": "Toilet LED",
         "sub": "off by hand 01:04"
        },
        {
         "cls": "cond",
         "name": "Toilet fan",
         "sub": "on by hand · no rise"
        },
        {
         "cls": "blk",
         "name": "Clear the air",
         "sub": "15 min"
        },
        {
         "cls": "light",
         "name": "Toilet fan off",
         "sub": "at 01:19"
        }
       ]
      },
      {
       "t": "00:58",
       "what": "Wardrobe LED turned off by hand",
       "why": "Left off until the wardrobe is empty for 60 s",
       "src": "Wardrobe",
       "sentence": "The Wardrobe LED was turned off by hand while someone was still seen there. A light turned off by hand stays off until the room has been empty for 60 s.",
       "chain": [
        {
         "cls": "light",
         "name": "Wardrobe LED",
         "sub": "off by hand 00:58"
        },
        {
         "cls": "sensor",
         "name": "Wardrobe Sensor",
         "sub": "someone there"
        },
        {
         "cls": "blk",
         "name": "Left off by hand",
         "sub": "until empty 60 s"
        }
       ]
      },
      {
       "t": "00:52",
       "what": "Bath fan on · humidity 51 → 63 % in 6 min",
       "why": "51 % remembered · off at ≤ 56 % or 01:52",
       "src": "Bathroom",
       "sentence": "Bathroom humidity rose from 51 % to 63 % in 6 min — more than 8 % within 10 min — so the fan came on. 51 % is remembered as “before”: the fan goes off at 56 % or at 01:52, whichever comes first.",
       "chain": [
        {
         "cls": "sensor",
         "name": "Bathroom Temp Sensor",
         "sub": "51 → 63 % in 6 min"
        },
        {
         "cls": "blk",
         "name": "Humidity baseline",
         "sub": "before = 51 %"
        },
        {
         "cls": "light",
         "name": "Bathroom fan on",
         "sub": "off ≤ 56 % or 01:52"
        }
       ]
      },
      {
       "t": "00:47",
       "what": "Staircase · going up (2.5 s, 2.3 m)",
       "why": "Stairs 10 %",
       "src": "Staircase",
       "sentence": "",
       "chain": []
      },
      {
       "t": "00:31",
       "what": "Bottom right · single",
       "why": "Staircase LED off",
       "src": "Staircase",
       "sentence": "",
       "chain": []
      },
      {
       "t": "00:00",
       "what": "Bathroom Temp Sensor silent for 2 h",
       "why": "Told Phone",
       "src": "House",
       "sentence": "",
       "chain": []
      }
     ]
    },
    {
     "day": "Yesterday",
     "rows": [
      {
       "t": "19:20",
       "what": "Washing machine finished",
       "why": "1 h 42 min · 0.9 kWh",
       "src": "House",
       "sentence": "",
       "chain": []
      },
      {
       "t": "07:30",
       "what": "Opened gently · 20 min",
       "why": "8 moves, slow start",
       "src": "Living Room",
       "sentence": "",
       "chain": []
      }
     ]
    }
   ],
   "foot": "5 routine entries left out · Everything shows them."
  },
  "all": {
   "days": [
    {
     "day": "Today",
     "rows": [
      {
       "t": "01:09",
       "what": "Staircase · going down (5.5 s, 2.4 m)",
       "why": "Stairs 10 %, Kitchen LED 40 % for 3 min",
       "src": "Staircase",
       "sentence": "Someone came down the stairs: the top sensor saw them first, the bottom one 5.5 s later and 2.4 m away. It’s night, so the stairs and handrail went to 10 % and the Kitchen LED to 40 % for 3 min. Nobody is in the entryway, so it won’t stay on longer.",
       "chain": [
        {
         "cls": "sensor",
         "name": "Hallway Motion Sensor",
         "sub": "01:09:12 · top"
        },
        {
         "cls": "sensor",
         "name": "Staircase Down Motion Sensor",
         "sub": "01:09:18 · 2.4 m"
        },
        {
         "cls": "blk",
         "name": "Direction: down",
         "sub": "5.5 s, within 30 s"
        },
        {
         "cls": "cond",
         "name": "Night",
         "sub": "from 23:00"
        },
        {
         "cls": "light",
         "name": "Kitchen LED 40 %",
         "sub": "until 01:12"
        }
       ]
      },
      {
       "t": "01:08",
       "what": "Hallway LED 10 %",
       "why": "Someone seen · night",
       "src": "Hallway",
       "sentence": "",
       "chain": []
      },
      {
       "t": "01:04",
       "what": "Toilet LED turned off by hand",
       "why": "Toilet fan clears the air · off at 01:19",
       "src": "Toilet",
       "sentence": "The fan was turned on by hand and the humidity didn’t rise, so it is clearing the air. The Toilet LED going off at 01:04 started its 15 min countdown; the light coming back on would make it wait.",
       "chain": [
        {
         "cls": "light",
         "name": "Toilet LED",
         "sub": "off by hand 01:04"
        },
        {
         "cls": "cond",
         "name": "Toilet fan",
         "sub": "on by hand · no rise"
        },
        {
         "cls": "blk",
         "name": "Clear the air",
         "sub": "15 min"
        },
        {
         "cls": "light",
         "name": "Toilet fan off",
         "sub": "at 01:19"
        }
       ]
      },
      {
       "t": "00:58",
       "what": "Wardrobe LED turned off by hand",
       "why": "Left off until the wardrobe is empty for 60 s",
       "src": "Wardrobe",
       "sentence": "The Wardrobe LED was turned off by hand while someone was still seen there. A light turned off by hand stays off until the room has been empty for 60 s.",
       "chain": [
        {
         "cls": "light",
         "name": "Wardrobe LED",
         "sub": "off by hand 00:58"
        },
        {
         "cls": "sensor",
         "name": "Wardrobe Sensor",
         "sub": "someone there"
        },
        {
         "cls": "blk",
         "name": "Left off by hand",
         "sub": "until empty 60 s"
        }
       ]
      },
      {
       "t": "00:55",
       "what": "Toilet LED 10 %",
       "why": "Someone seen · night",
       "src": "Toilet",
       "sentence": "",
       "chain": []
      },
      {
       "t": "00:52",
       "what": "Bath fan on · humidity 51 → 63 % in 6 min",
       "why": "51 % remembered · off at ≤ 56 % or 01:52",
       "src": "Bathroom",
       "sentence": "Bathroom humidity rose from 51 % to 63 % in 6 min — more than 8 % within 10 min — so the fan came on. 51 % is remembered as “before”: the fan goes off at 56 % or at 01:52, whichever comes first.",
       "chain": [
        {
         "cls": "sensor",
         "name": "Bathroom Temp Sensor",
         "sub": "51 → 63 % in 6 min"
        },
        {
         "cls": "blk",
         "name": "Humidity baseline",
         "sub": "before = 51 %"
        },
        {
         "cls": "light",
         "name": "Bathroom fan on",
         "sub": "off ≤ 56 % or 01:52"
        }
       ]
      },
      {
       "t": "00:50",
       "what": "Inside bottom · single",
       "why": "Bathroom LED 10 %",
       "src": "Bathroom",
       "sentence": "",
       "chain": []
      },
      {
       "t": "00:47",
       "what": "Staircase · going up (2.5 s, 2.3 m)",
       "why": "Stairs 10 %",
       "src": "Staircase",
       "sentence": "",
       "chain": []
      },
      {
       "t": "00:41",
       "what": "Wardrobe LED 5 %",
       "why": "Someone seen · night",
       "src": "Wardrobe",
       "sentence": "",
       "chain": []
      },
      {
       "t": "00:31",
       "what": "Bottom right · single",
       "why": "Staircase LED off",
       "src": "Staircase",
       "sentence": "",
       "chain": []
      },
      {
       "t": "00:00",
       "what": "Bathroom Temp Sensor silent for 2 h",
       "why": "Told Phone",
       "src": "House",
       "sentence": "",
       "chain": []
      }
     ]
    },
    {
     "day": "Yesterday",
     "rows": [
      {
       "t": "23:00",
       "what": "Night starts",
       "why": "Settings · 23:00",
       "src": "House",
       "sentence": "Night starts at 23:00, as set in Settings. Lights that come on from now use their night brightness.",
       "chain": [
        {
         "cls": "cond",
         "name": "Night starts",
         "sub": "23:00"
        }
       ]
      },
      {
       "t": "19:20",
       "what": "Washing machine finished",
       "why": "1 h 42 min · 0.9 kWh",
       "src": "House",
       "sentence": "",
       "chain": []
      },
      {
       "t": "07:30",
       "what": "Opened gently · 20 min",
       "why": "8 moves, slow start",
       "src": "Living Room",
       "sentence": "",
       "chain": []
      }
     ]
    }
   ],
   "foot": "Everything, including time-of-day changes and ignored readings."
  }
 },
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
   },
   {
    "key": "row:dryer_presence:dryer.when:“Within 1.5 m” needs a distance sensor, and none is picked. Pick one, or take the distance limit away.",
    "severity": "warning",
    "title": "Dryer presence can’t run as set up",
    "detail": "“Within 1.5 m” needs a distance sensor, and none is picked. Pick one, or take the distance limit away.",
    "automation_id": "dryer_presence",
    "automation": "Dryer presence",
    "since": null
   },
   {
    "key": "row:dryer_presence:dryer.when:sensor.dryer_plug_energy is not a motion, occupancy or presence sensor, so it can’t see someone. Pick one that is, or take the distance limit away.",
    "severity": "warning",
    "title": "Dryer presence can’t run as set up",
    "detail": "sensor.dryer_plug_energy is not a motion, occupancy or presence sensor, so it can’t see someone. Pick one that is, or take the distance limit away.",
    "automation_id": "dryer_presence",
    "automation": "Dryer presence",
    "since": null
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
   },
   {
    "id": "washing_machine",
    "name": "Washing machine",
    "room": "House",
    "state": "Running · 38 min · started 00:32 · drawing 1,840 W",
    "dot": "on"
   }
  ],
  "nothing_line": "",
  "today": [
   {
    "t": "01:09",
    "what": "Staircase · going down (5.5 s, 2.4 m)",
    "why": "Stairs 10 %, Kitchen LED 40 % for 3 min",
    "src": "Staircase",
    "sentence": "Someone came down the stairs: the top sensor saw them first, the bottom one 5.5 s later and 2.4 m away. It’s night, so the stairs and handrail went to 10 % and the Kitchen LED to 40 % for 3 min. Nobody is in the entryway, so it won’t stay on longer.",
    "chain": [
     {
      "cls": "sensor",
      "name": "Hallway Motion Sensor",
      "sub": "01:09:12 · top"
     },
     {
      "cls": "sensor",
      "name": "Staircase Down Motion Sensor",
      "sub": "01:09:18 · 2.4 m"
     },
     {
      "cls": "blk",
      "name": "Direction: down",
      "sub": "5.5 s, within 30 s"
     },
     {
      "cls": "cond",
      "name": "Night",
      "sub": "from 23:00"
     },
     {
      "cls": "light",
      "name": "Kitchen LED 40 %",
      "sub": "until 01:12"
     }
    ]
   },
   {
    "t": "01:04",
    "what": "Toilet LED turned off by hand",
    "why": "Toilet fan clears the air · off at 01:19",
    "src": "Toilet",
    "sentence": "The fan was turned on by hand and the humidity didn’t rise, so it is clearing the air. The Toilet LED going off at 01:04 started its 15 min countdown; the light coming back on would make it wait.",
    "chain": [
     {
      "cls": "light",
      "name": "Toilet LED",
      "sub": "off by hand 01:04"
     },
     {
      "cls": "cond",
      "name": "Toilet fan",
      "sub": "on by hand · no rise"
     },
     {
      "cls": "blk",
      "name": "Clear the air",
      "sub": "15 min"
     },
     {
      "cls": "light",
      "name": "Toilet fan off",
      "sub": "at 01:19"
     }
    ]
   },
   {
    "t": "00:58",
    "what": "Wardrobe LED turned off by hand",
    "why": "Left off until the wardrobe is empty for 60 s",
    "src": "Wardrobe",
    "sentence": "The Wardrobe LED was turned off by hand while someone was still seen there. A light turned off by hand stays off until the room has been empty for 60 s.",
    "chain": [
     {
      "cls": "light",
      "name": "Wardrobe LED",
      "sub": "off by hand 00:58"
     },
     {
      "cls": "sensor",
      "name": "Wardrobe Sensor",
      "sub": "someone there"
     },
     {
      "cls": "blk",
      "name": "Left off by hand",
      "sub": "until empty 60 s"
     }
    ]
   },
   {
    "t": "00:52",
    "what": "Bath fan on · humidity 51 → 63 % in 6 min",
    "why": "51 % remembered · off at ≤ 56 % or 01:52",
    "src": "Bathroom",
    "sentence": "Bathroom humidity rose from 51 % to 63 % in 6 min — more than 8 % within 10 min — so the fan came on. 51 % is remembered as “before”: the fan goes off at 56 % or at 01:52, whichever comes first.",
    "chain": [
     {
      "cls": "sensor",
      "name": "Bathroom Temp Sensor",
      "sub": "51 → 63 % in 6 min"
     },
     {
      "cls": "blk",
      "name": "Humidity baseline",
      "sub": "before = 51 %"
     },
     {
      "cls": "light",
      "name": "Bathroom fan on",
      "sub": "off ≤ 56 % or 01:52"
     }
    ]
   }
  ],
  "today_line": "4 of 7 today",
  "areas": [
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
      "foot": "Last ran 00:52",
      "replaced": "",
      "has_trips": false,
      "spark_aria": "Humidity: 51 % before, up to 79 %, now 66 %"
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
      "foot": "Last ran 00:50",
      "replaced": "",
      "has_trips": false,
      "spark_aria": ""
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
      "foot": "Last ran 01:08",
      "replaced": "",
      "has_trips": false,
      "spark_aria": ""
     },
     {
      "id": "dryer_presence",
      "name": "Dryer presence",
      "recipe": "Your own steps",
      "recipe_id": null,
      "on": true,
      "old": "",
      "line": [
       {
        "text": "When ",
        "cls": ""
       },
       {
        "text": "Dryer plug energy",
        "cls": "k"
       },
       {
        "text": " sees someone within ",
        "cls": ""
       },
       {
        "text": "1.5 m",
        "cls": "k"
       },
       {
        "text": " → ",
        "cls": ""
       },
       {
        "text": "Hallway LED",
        "cls": "k"
       },
       {
        "text": " on",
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
      "short": "",
      "foot": "Not run yet",
      "replaced": "",
      "has_trips": false,
      "spark_aria": ""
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
      "foot": "Last ran yesterday 07:30",
      "replaced": "",
      "has_trips": false,
      "spark_aria": ""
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
      "foot": "Off · the old automation “Pantry Light” still runs until this is switched on",
      "replaced": "",
      "has_trips": false
     }
    ]
   },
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
        "field": "lights.evening",
        "label": "Stairs evening",
        "val": "30",
        "unit": "%",
        "step": 5,
        "scale": 1
       },
       {
        "field": "lights.night",
        "label": "night",
        "val": "10",
        "unit": "%",
        "step": 5,
        "scale": 1
       },
       {
        "field": "down_lights.night",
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
      "foot": "Last ran 01:09 · 2 times today",
      "replaced": "",
      "has_trips": true,
      "spark_aria": ""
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
      "foot": "Last ran 00:31 · 1 press today",
      "replaced": "",
      "has_trips": false,
      "spark_aria": ""
     },
     {
      "id": "landing_stairs",
      "name": "Landing stairs",
      "recipe": "Your own steps",
      "recipe_id": null,
      "on": true,
      "old": "",
      "line": [
       {
        "text": "When ",
        "cls": ""
       },
       {
        "text": "Staircase Down Motion Sensor",
        "cls": "k"
       },
       {
        "text": " turns on · or ",
        "cls": ""
       },
       {
        "text": "Hallway Motion Sensor",
        "cls": "k"
       },
       {
        "text": " turns on it is ",
        "cls": ""
       },
       {
        "text": "evening",
        "cls": "k"
       },
       {
        "text": " or ",
        "cls": ""
       },
       {
        "text": "night",
        "cls": "k"
       },
       {
        "text": " → ",
        "cls": ""
       },
       {
        "text": "Staircase LED",
        "cls": "k"
       },
       {
        "text": " ",
        "cls": ""
       },
       {
        "text": "Handrail LED",
        "cls": "k"
       },
       {
        "text": " on at ",
        "cls": ""
       },
       {
        "text": "30 %",
        "cls": "k"
       },
       {
        "text": " evening, ",
        "cls": ""
       },
       {
        "text": "10 %",
        "cls": "k"
       },
       {
        "text": " night and Direction — bottom then top within ",
        "cls": ""
       },
       {
        "text": "30 s",
        "cls": "k"
       },
       {
        "text": " is up, the other way down",
        "cls": ""
       }
      ],
      "running": false,
      "held": false,
      "live": "No trips yet",
      "live_sub": "",
      "live_cls": "",
      "spark": "",
      "map": [],
      "quick": [],
      "short": "No trips yet",
      "foot": "Not run yet",
      "replaced": "",
      "has_trips": true,
      "spark_aria": ""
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
      "foot": "Last ran 01:04",
      "replaced": "",
      "has_trips": false,
      "spark_aria": ""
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
      "foot": "Last ran 00:55",
      "replaced": "",
      "has_trips": false,
      "spark_aria": ""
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
      "foot": "Last ran 00:58",
      "replaced": "",
      "has_trips": false,
      "spark_aria": ""
     }
    ]
   },
   {
    "room": "House",
    "state": "running · 38 min",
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
      "foot": "Last ran 00:00",
      "replaced": "",
      "has_trips": false,
      "spark_aria": ""
     },
     {
      "id": "washing_machine",
      "name": "Washing machine",
      "recipe": "Appliance finished",
      "recipe_id": "appliance",
      "on": true,
      "old": "Appliance Cycle · Washing machine",
      "line": [
       {
        "text": "Washing machine starts and finishes → tell Phone time, energy and cost",
        "cls": ""
       }
      ],
      "running": true,
      "held": false,
      "live": "Running · 38 min",
      "live_sub": "started 00:32 · drawing 1,840 W",
      "live_cls": "",
      "spark": "",
      "map": [],
      "quick": [],
      "short": "Running · 38 min",
      "foot": "Last ran yesterday 19:20",
      "replaced": "",
      "has_trips": false,
      "switch_on": {
       "question": "Switch on Washing machine? This turns off the Appliance Cycle entry “Washing machine” and Roomwise takes over sensor.washing_machine_cycle. Same entity id, so its history, dashboards and other automations carry on. The cycle running now is picked up where it is.",
       "foot": "Replaces the Appliance Cycle entry “Washing machine” and the old automation “Washing machine notify”"
      },
      "spark_aria": ""
     },
     {
      "id": "tariff_sync",
      "name": "Tariff sync",
      "recipe": "Tariff sync",
      "recipe_id": "tariff",
      "on": false,
      "old": "",
      "line": [
       {
        "text": "binary_sensor.night_tariff on → ",
        "cls": ""
       },
       {
        "text": "night",
        "cls": "k"
       },
       {
        "text": ", off → ",
        "cls": ""
       },
       {
        "text": "day",
        "cls": "k"
       },
       {
        "text": " · select.washing_machine_monthly",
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
      "foot": "Off",
      "replaced": "Replaced by Electricity tariff — delete it when you like",
      "has_trips": false
     }
    ]
   }
  ],
  "running_count": 6,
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
   },
   {
    "room": "Staircase · Landing stairs",
    "srcs": [
     {
      "cls": "node sensor",
      "name": "Staircase Down Motion Sensor",
      "sub": "turns on"
     },
     {
      "cls": "node sensor",
      "name": "Hallway Motion Sensor",
      "sub": "turns on"
     }
    ],
    "block": "Your own steps",
    "sub": "4 steps",
    "outs": [
     {
      "cls": "chip lt",
      "name": "Staircase LED"
     },
     {
      "cls": "chip lt",
      "name": "Handrail LED"
     }
    ],
    "open": "landing_stairs"
   },
   {
    "room": "Hallway · Dryer presence",
    "srcs": [
     {
      "cls": "node sensor",
      "name": "Dryer plug energy",
      "sub": "turns on"
     }
    ],
    "block": "Your own steps",
    "sub": "2 steps",
    "outs": [
     {
      "cls": "chip lt",
      "name": "Hallway LED"
     }
    ],
    "open": "dryer_presence"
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
  "made": [
   {
    "name": "Washing machine cycle",
    "by": "Washing machine · Appliance cycle",
    "id": "sensor.washing_machine_cycle",
    "state": "running",
    "sub": "",
    "automation_id": "washing_machine"
   },
   {
    "name": "Washing machine monthly day",
    "by": "Washing machine · by tariff zone",
    "id": "sensor.washing_machine_monthly_day",
    "state": "14.2",
    "sub": "kWh",
    "automation_id": "washing_machine"
   },
   {
    "name": "Washing machine monthly night",
    "by": "Washing machine · by tariff zone",
    "id": "sensor.washing_machine_monthly_night",
    "state": "6.8",
    "sub": "kWh",
    "automation_id": "washing_machine"
   },
   {
    "name": "Electricity tariff",
    "by": "Settings · Electricity tariff",
    "id": "sensor.electricity_tariff",
    "state": "night",
    "sub": "",
    "automation_id": null
   },
   {
    "name": "Electricity price",
    "by": "Settings · Electricity tariff",
    "id": "sensor.electricity_price",
    "state": "4.32",
    "sub": "UAH/kWh",
    "automation_id": null
   },
   {
    "name": "Roomwise problems",
    "by": "Roomwise",
    "id": "binary_sensor.roomwise_problems",
    "state": "on",
    "sub": "",
    "automation_id": null
   }
  ],
  "tariff": null,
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
   "silent_min": 120,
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
 "no_problems": [
  {
   "key": "row:dryer_presence:dryer.when:“Within 1.5 m” needs a distance sensor, and none is picked. Pick one, or take the distance limit away.",
   "severity": "warning",
   "title": "Dryer presence can’t run as set up",
   "detail": "“Within 1.5 m” needs a distance sensor, and none is picked. Pick one, or take the distance limit away.",
   "automation_id": "dryer_presence",
   "automation": "Dryer presence",
   "since": null
  },
  {
   "key": "row:dryer_presence:dryer.when:sensor.dryer_plug_energy is not a motion, occupancy or presence sensor, so it can’t see someone. Pick one that is, or take the distance limit away.",
   "severity": "warning",
   "title": "Dryer presence can’t run as set up",
   "detail": "sensor.dryer_plug_energy is not a motion, occupancy or presence sensor, so it can’t see someone. Pick one that is, or take the distance limit away.",
   "automation_id": "dryer_presence",
   "automation": "Dryer presence",
   "since": null
  }
 ],
 "details": {
  "staircase_lights": {
   "sections": [
    {
     "key": "sensors",
     "title": "Sensors",
     "sub": "the order they see you in is the direction",
     "inputs": [
      {
       "key": "bottom",
       "kind": "motion sensor",
       "default": null,
       "label": "Bottom of the stairs",
       "help": "",
       "section": "sensors",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "top",
       "kind": "motion sensor",
       "default": null,
       "label": "Top of the stairs",
       "help": "",
       "section": "sensors",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "bottom_distance",
       "kind": "sensor",
       "default": null,
       "label": "Bottom sensor’s distance",
       "help": "",
       "section": "sensors",
       "optional": true,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "max_m",
       "kind": "metres",
       "default": 2.6,
       "label": "Bottom sensor counts within",
       "help": "Farther is someone walking past on the 1st floor. 0 m: any distance.",
       "section": "sensors",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "top_distance",
       "kind": "sensor",
       "default": null,
       "label": "Top sensor distance",
       "help": "",
       "section": "sensors",
       "optional": true,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "top_max_m",
       "kind": "metres",
       "default": 1.5,
       "label": "Top sensor counts within",
       "help": "Farther is someone walking past upstairs, not going down.",
       "section": "sensors",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "window_s",
       "kind": "seconds",
       "default": 30,
       "label": "The other sensor within",
       "help": "",
       "section": "sensors",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": 1,
       "options": [],
       "per_light": false
      }
     ]
    },
    {
     "key": "stairs",
     "title": "The stairs",
     "sub": "both directions, by time of day",
     "inputs": [
      {
       "key": "lights",
       "kind": "lights by time of day",
       "default": {},
       "label": "Lights",
       "help": "",
       "section": "stairs",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": true
      },
      {
       "key": "off_after_s",
       "kind": "seconds",
       "default": 10,
       "label": "Off after you’ve left",
       "help": "",
       "section": "stairs",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "one_end_s",
       "kind": "seconds",
       "default": 20,
       "label": "Only one end saw someone: off after",
       "help": "",
       "section": "stairs",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      }
     ]
    },
    {
     "key": "down",
     "title": "Going down",
     "sub": "also a light on the 1st floor",
     "inputs": [
      {
       "key": "down_lights",
       "kind": "lights by time of day",
       "default": {},
       "label": "Lights",
       "help": "Not picked. The stairs work without it: going down just lights the stairs.",
       "section": "down",
       "optional": true,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": true
      },
      {
       "key": "down_for_s",
       "kind": "seconds",
       "default": 180,
       "label": "On for",
       "help": "",
       "section": "down",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "keep_on_while",
       "kind": "sensor",
       "default": null,
       "label": "Longer while someone is seen by",
       "help": "Or nobody: just the minutes.",
       "section": "down",
       "optional": true,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      }
     ]
    }
   ],
   "inputs": [
    {
     "key": "bottom",
     "kind": "motion sensor",
     "default": null,
     "label": "Bottom of the stairs",
     "help": "",
     "section": "sensors",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "top",
     "kind": "motion sensor",
     "default": null,
     "label": "Top of the stairs",
     "help": "",
     "section": "sensors",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "bottom_distance",
     "kind": "sensor",
     "default": null,
     "label": "Bottom sensor’s distance",
     "help": "",
     "section": "sensors",
     "optional": true,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "max_m",
     "kind": "metres",
     "default": 2.6,
     "label": "Bottom sensor counts within",
     "help": "Farther is someone walking past on the 1st floor. 0 m: any distance.",
     "section": "sensors",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "top_distance",
     "kind": "sensor",
     "default": null,
     "label": "Top sensor distance",
     "help": "",
     "section": "sensors",
     "optional": true,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "top_max_m",
     "kind": "metres",
     "default": 1.5,
     "label": "Top sensor counts within",
     "help": "Farther is someone walking past upstairs, not going down.",
     "section": "sensors",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "window_s",
     "kind": "seconds",
     "default": 30,
     "label": "The other sensor within",
     "help": "",
     "section": "sensors",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": 1,
     "options": [],
     "per_light": false
    },
    {
     "key": "lights",
     "kind": "lights by time of day",
     "default": {},
     "label": "Lights",
     "help": "",
     "section": "stairs",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": true
    },
    {
     "key": "off_after_s",
     "kind": "seconds",
     "default": 10,
     "label": "Off after you’ve left",
     "help": "",
     "section": "stairs",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "one_end_s",
     "kind": "seconds",
     "default": 20,
     "label": "Only one end saw someone: off after",
     "help": "",
     "section": "stairs",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "down_lights",
     "kind": "lights by time of day",
     "default": {},
     "label": "Lights",
     "help": "Not picked. The stairs work without it: going down just lights the stairs.",
     "section": "down",
     "optional": true,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": true
    },
    {
     "key": "down_for_s",
     "kind": "seconds",
     "default": 180,
     "label": "On for",
     "help": "",
     "section": "down",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "keep_on_while",
     "kind": "sensor",
     "default": null,
     "label": "Longer while someone is seen by",
     "help": "Or nobody: just the minutes.",
     "section": "down",
     "optional": true,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    }
   ],
   "new_inputs": [
    "top_max_m"
   ],
   "recipe_from": {
    "id": "staircase",
    "name": "Staircase",
    "library": true
   },
   "chip_inputs": {
    "stairs.when/triggers/0/entity": "bottom",
    "stairs.when/triggers/0/within_m": "max_m",
    "stairs.when/triggers/0/distance": "bottom_distance",
    "stairs.when/triggers/1/entity": "top",
    "stairs.when/triggers/1/within_m": "top_max_m",
    "stairs.when/triggers/1/distance": "top_distance",
    "stairs.if/condition/periods": "lights",
    "stairs.then/action/targets": "lights",
    "stairs.direction/settings/a": "bottom",
    "stairs.direction/settings/b": "top",
    "stairs.direction/settings/a_distance": "bottom_distance",
    "stairs.direction/settings/a_max_m": "max_m",
    "stairs.direction/settings/b_distance": "top_distance",
    "stairs.direction/settings/b_max_m": "top_max_m",
    "stairs.direction/settings/window_s": "window_s",
    "stairs.up/action/targets": "lights",
    "stairs.up/action/after_s": "off_after_s",
    "stairs.down/action/targets": "down_lights",
    "stairs.down/action/for_s": "down_for_s",
    "stairs.down/action/keep_on_while": "keep_on_while",
    "stairs.down_stairs/action/targets": "lights",
    "stairs.down_stairs/action/after_s": "off_after_s",
    "stairs.one_end/action/targets": "lights",
    "stairs.one_end/action/after_s": "one_end_s"
   },
   "also": {
    "binary_sensor.stairs_top": "it also lights the hallway, in its own automation"
   },
   "cycle": null,
   "pw": [],
   "switch_on": null,
   "replaced": "",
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
    "light.fixture_rail_led": "Handrail LED",
    "light.kitchen_led": "Kitchen LED",
    "binary_sensor.entryway": "Датчик у коридорі"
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
     "k": "Датчик у коридорі",
     "v": "nobody · not keeping it on"
    },
    {
     "k": "Today",
     "v": "1 up · 1 down · 1 walk-past ignored"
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
   "has_trips": true,
   "own_steps": null,
   "row_problems": {},
   "steps": [
    {
     "kw": "WHEN",
     "kw_cls": "kw when",
     "parts": [
      {
       "text": "Staircase Down Motion Sensor",
       "cls": "chip sn",
       "edit": {
        "id": "stairs.when",
        "path": "triggers/0/entity",
        "kind": "entity",
        "role": "presence"
       }
      },
      {
       "text": "sees someone within",
       "cls": "w"
      },
      {
       "text": "2.6 m",
       "cls": "chip num",
       "edit": {
        "id": "stairs.when",
        "path": "triggers/0/within_m",
        "kind": "number",
        "unit": "m",
        "scale": 1,
        "int": false,
        "min": 0,
        "max": null
       }
      },
      {
       "text": "· or",
       "cls": "w"
      },
      {
       "text": "Hallway Motion Sensor",
       "cls": "chip sn",
       "edit": {
        "id": "stairs.when",
        "path": "triggers/1/entity",
        "kind": "entity",
        "role": "sensor"
       }
      },
      {
       "text": "does",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "stairs.when"
     ],
     "at": ""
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
       "cls": "chip",
       "edit": {
        "id": "stairs.if",
        "path": "condition/periods",
        "kind": "periods"
       }
      },
      {
       "text": "or",
       "cls": "w"
      },
      {
       "text": "night",
       "cls": "chip",
       "edit": {
        "id": "stairs.if",
        "path": "condition/periods",
        "kind": "periods"
       }
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "stairs.if"
     ],
     "at": ""
    },
    {
     "kw": "THEN",
     "kw_cls": "kw then",
     "parts": [
      {
       "text": "Staircase LED",
       "cls": "chip lt",
       "edit": {
        "id": "stairs.then",
        "path": "action/targets",
        "kind": "entities",
        "role": "light"
       }
      },
      {
       "text": "Handrail LED",
       "cls": "chip lt",
       "edit": {
        "id": "stairs.then",
        "path": "action/targets",
        "kind": "entities",
        "role": "light"
       }
      },
      {
       "text": "on at",
       "cls": "w"
      },
      {
       "text": "30 %",
       "cls": "chip num",
       "edit": {
        "id": "stairs.then",
        "path": "action/brightness/evening",
        "kind": "number",
        "unit": "%",
        "scale": 1,
        "int": true,
        "min": 1,
        "max": 100
       }
      },
      {
       "text": "evening,",
       "cls": "w"
      },
      {
       "text": "10 %",
       "cls": "chip num",
       "edit": {
        "id": "stairs.then",
        "path": "action/brightness/night",
        "kind": "number",
        "unit": "%",
        "scale": 1,
        "int": true,
        "min": 1,
        "max": 100
       }
      },
      {
       "text": "night",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "stairs.then"
     ],
     "at": ""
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
       "cls": "chip num",
       "edit": {
        "id": "stairs.direction",
        "path": "settings/window_s",
        "kind": "number",
        "unit": "s",
        "scale": 1
       }
      },
      {
       "text": "is up, the other way down",
       "cls": "w"
      }
     ],
     "note": "Remembers which end saw someone first, through a restart. Every trip shows in Trips.",
     "ind": false,
     "ids": [
      "stairs.direction"
     ],
     "at": ""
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
       "cls": "chip lt",
       "edit": {
        "id": "stairs.up",
        "path": "action/targets",
        "kind": "entities",
        "role": "light"
       }
      },
      {
       "text": "Handrail LED",
       "cls": "chip lt",
       "edit": {
        "id": "stairs.up",
        "path": "action/targets",
        "kind": "entities",
        "role": "light"
       }
      },
      {
       "text": "off",
       "cls": "w"
      },
      {
       "text": "after",
       "cls": "w"
      },
      {
       "text": "10 s",
       "cls": "chip num",
       "edit": {
        "id": "stairs.up",
        "path": "action/after_s",
        "kind": "number",
        "unit": "s",
        "scale": 1
       }
      }
     ],
     "note": "",
     "ind": true,
     "ids": [
      "stairs.up"
     ],
     "at": "stairs.direction/up"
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
       "cls": "chip lt",
       "edit": {
        "id": "stairs.down",
        "path": "action/targets",
        "kind": "entities",
        "role": "light"
       }
      },
      {
       "text": "on at",
       "cls": "w"
      },
      {
       "text": "60 %",
       "cls": "chip num",
       "edit": {
        "id": "stairs.down",
        "path": "action/brightness/evening",
        "kind": "number",
        "unit": "%",
        "scale": 1,
        "int": true,
        "min": 1,
        "max": 100
       }
      },
      {
       "text": "40 %",
       "cls": "chip num",
       "edit": {
        "id": "stairs.down",
        "path": "action/brightness/night",
        "kind": "number",
        "unit": "%",
        "scale": 1,
        "int": true,
        "min": 1,
        "max": 100
       }
      },
      {
       "text": "for",
       "cls": "w"
      },
      {
       "text": "3 min",
       "cls": "chip num",
       "edit": {
        "id": "stairs.down",
        "path": "action/for_s",
        "kind": "number",
        "unit": "min",
        "scale": 60
       }
      },
      {
       "text": "· longer while",
       "cls": "w"
      },
      {
       "text": "Датчик у коридорі",
       "cls": "chip sn",
       "edit": {
        "id": "stairs.down",
        "path": "action/keep_on_while",
        "kind": "entity",
        "role": "presence"
       }
      },
      {
       "text": "sees someone · stairs off after",
       "cls": "w"
      },
      {
       "text": "10 s",
       "cls": "chip num",
       "edit": {
        "id": "stairs.down_stairs",
        "path": "action/after_s",
        "kind": "number",
        "unit": "s",
        "scale": 1
       }
      }
     ],
     "note": "",
     "ind": true,
     "ids": [
      "stairs.down",
      "stairs.down_stairs"
     ],
     "at": "stairs.direction/down"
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
       "cls": "chip lt",
       "edit": {
        "id": "stairs.one_end",
        "path": "action/targets",
        "kind": "entities",
        "role": "light"
       }
      },
      {
       "text": "Handrail LED",
       "cls": "chip lt",
       "edit": {
        "id": "stairs.one_end",
        "path": "action/targets",
        "kind": "entities",
        "role": "light"
       }
      },
      {
       "text": "off",
       "cls": "w"
      },
      {
       "text": "after",
       "cls": "w"
      },
      {
       "text": "20 s",
       "cls": "chip num",
       "edit": {
        "id": "stairs.one_end",
        "path": "action/after_s",
        "kind": "number",
        "unit": "s",
        "scale": 1
       }
      }
     ],
     "note": "",
     "ind": true,
     "ids": [
      "stairs.one_end"
     ],
     "at": "stairs.direction/one_end"
    }
   ],
   "rows": [
    {
     "id": "stairs.when",
     "kind": "when",
     "triggers": [
      {
       "kind": "state",
       "entity": "binary_sensor.stairs_bottom",
       "to": "on",
       "from": "off",
       "within_m": 2.6,
       "distance": "sensor.stairs_bottom_distance"
      },
      {
       "kind": "state",
       "entity": "binary_sensor.stairs_top",
       "to": "on",
       "from": "off"
      }
     ]
    },
    {
     "id": "stairs.if",
     "kind": "if",
     "condition": {
      "kind": "period",
      "periods": [
       "evening",
       "night"
      ]
     }
    },
    {
     "id": "stairs.then",
     "kind": "then",
     "action": {
      "kind": "light_on",
      "targets": [
       "light.staircase_led",
       "light.fixture_rail_led"
      ],
      "brightness": {
       "evening": 30,
       "night": 10
      }
     },
     "settings": {
      "holds": true
     }
    },
    {
     "id": "stairs.direction",
     "kind": "block",
     "block": "direction",
     "settings": {
      "a": "binary_sensor.stairs_bottom",
      "b": "binary_sensor.stairs_top",
      "a_distance": "sensor.stairs_bottom_distance",
      "a_max_m": 2.6,
      "b_distance": null,
      "b_max_m": 1.5,
      "window_s": 30,
      "did": {
       "up": {
        "evening": "Stairs 30 %",
        "night": "Stairs 10 %"
       },
       "down": {
        "evening": "Stairs 30 %, {light.kitchen_led} 60 % for 3 min",
        "night": "Stairs 10 %, {light.kitchen_led} 40 % for 3 min"
       },
       "one_end": "One end only · stairs lit 20 s"
      },
      "say": {
       "up": {
        "evening": {
         "so": "Evening, so the stairs and handrail went to 30 % and off 10 s after.",
         "light": [
          "Stairs 30 %",
          "off 10 s after"
         ]
        },
        "night": {
         "so": "Night, so the stairs and handrail went to 10 % and off 10 s after.",
         "light": [
          "Stairs 10 %",
          "off 10 s after"
         ]
        }
       },
       "down": {
        "evening": {
         "so": "It’s evening, so the stairs and handrail went to 30 % and the {light.kitchen_led} to 60 % for 3 min, longer while {binary_sensor.entryway} sees someone.",
         "light": [
          "{light.kitchen_led} 60 %",
          "for 3 min"
         ]
        },
        "night": {
         "so": "It’s night, so the stairs and handrail went to 10 % and the {light.kitchen_led} to 40 % for 3 min, longer while {binary_sensor.entryway} sees someone.",
         "light": [
          "{light.kitchen_led} 40 %",
          "for 3 min"
         ]
        }
       },
       "one_end": {
        "evening": {
         "so": "It’s evening, so the stairs go off 20 s later.",
         "light": [
          "Stairs 30 %",
          "off 20 s after"
         ]
        },
        "night": {
         "so": "It’s night, so the stairs go off 20 s later.",
         "light": [
          "Stairs 10 %",
          "off 20 s after"
         ]
        }
       }
      }
     },
     "branches": {
      "up": [
       {
        "id": "stairs.up",
        "kind": "then",
        "action": {
         "kind": "light_off",
         "targets": [
          "light.staircase_led",
          "light.fixture_rail_led"
         ],
         "after_s": 10
        },
        "settings": {
         "holds": true
        }
       }
      ],
      "down": [
       {
        "id": "stairs.down",
        "kind": "then",
        "action": {
         "kind": "light_on",
         "targets": [
          "light.kitchen_led"
         ],
         "brightness": {
          "evening": 60,
          "night": 40
         },
         "for_s": 180,
         "keep_on_while": "binary_sensor.entryway"
        },
        "settings": {
         "holds": true
        }
       },
       {
        "id": "stairs.down_stairs",
        "kind": "then",
        "action": {
         "kind": "light_off",
         "targets": [
          "light.staircase_led",
          "light.fixture_rail_led"
         ],
         "after_s": 10
        },
        "settings": {
         "holds": true
        }
       }
      ],
      "one_end": [
       {
        "id": "stairs.one_end",
        "kind": "then",
        "action": {
         "kind": "light_off",
         "targets": [
          "light.staircase_led",
          "light.fixture_rail_led"
         ],
         "after_s": 20
        },
        "settings": {
         "holds": true
        }
       }
      ]
     }
    }
   ],
   "recipe_note": "Made from the Staircase recipe. Change a step and this becomes your own copy; the recipe and other automations made from it don’t change.",
   "form": {
    "bottom": "binary_sensor.stairs_bottom",
    "top": "binary_sensor.stairs_top",
    "bottom_distance": "sensor.stairs_bottom_distance",
    "max_m": 2.6,
    "top_distance": null,
    "top_max_m": 1.5,
    "window_s": 30,
    "lights": {
     "day": {
      "regular": [],
      "dimmable": []
     },
     "evening": {
      "regular": [],
      "dimmable": [
       "light.staircase_led",
       "light.fixture_rail_led"
      ]
     },
     "night": {
      "regular": [],
      "dimmable": [
       "light.staircase_led",
       "light.fixture_rail_led"
      ]
     }
    },
    "off_after_s": 10,
    "one_end_s": 20,
    "down_lights": {
     "day": {
      "regular": [],
      "dimmable": []
     },
     "evening": {
      "regular": [],
      "dimmable": [
       "light.kitchen_led"
      ],
      "levels": {
       "light.kitchen_led": 60
      }
     },
     "night": {
      "regular": [],
      "dimmable": [
       "light.kitchen_led"
      ],
      "levels": {
       "light.kitchen_led": 40
      }
     }
    },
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
     "key": "top_distance",
     "kind": "entity",
     "default": null,
     "house_key": null
    },
    {
     "key": "top_max_m",
     "kind": "metres",
     "default": 1.5,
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
     "kind": "period_lights",
     "default": {},
     "house_key": null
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
     "kind": "period_lights",
     "default": {},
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
   "made_for_ha": [],
   "house_brightness": {
    "day": 70,
    "evening": 30,
    "night": 10
   },
   "house_from": []
  },
  "staircase_down_switch": {
   "sections": [
    {
     "key": "buttons",
     "title": "Buttons",
     "sub": "press one on the wall to find it here",
     "inputs": [
      {
       "key": "devices",
       "kind": "switches",
       "default": [],
       "label": "Switch",
       "help": "",
       "section": "buttons",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "buttons",
       "kind": "buttons",
       "default": {},
       "label": "Buttons",
       "help": "",
       "section": "buttons",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      }
     ]
    },
    {
     "key": "steps",
     "title": "Dimmable lights",
     "sub": "where a light starts when this switch turns it on, and what a double click does",
     "inputs": [
      {
       "key": "steps",
       "kind": "brightness steps",
       "default": "house.steps",
       "label": "Steps",
       "help": "Each double click moves one step: up to the top, then back down. The light has to be on. 2 to 6 steps.",
       "section": "steps",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "start_low",
       "kind": "start low",
       "default": "house.start_low",
       "label": "Start at the lowest step",
       "help": "A toggle click on its wall switch starts the light at the lowest step. Off, or by day: it comes on as it was.",
       "section": "steps",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "lights",
       "kind": "light settings",
       "default": {},
       "label": "Lights",
       "help": "A dimmable light’s own double-click steps and start-low, turned on by its wall switch.",
       "section": "steps",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      }
     ]
    }
   ],
   "inputs": [
    {
     "key": "devices",
     "kind": "switches",
     "default": [],
     "label": "Switch",
     "help": "",
     "section": "buttons",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "buttons",
     "kind": "buttons",
     "default": {},
     "label": "Buttons",
     "help": "",
     "section": "buttons",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "steps",
     "kind": "brightness steps",
     "default": "house.steps",
     "label": "Steps",
     "help": "Each double click moves one step: up to the top, then back down. The light has to be on. 2 to 6 steps.",
     "section": "steps",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "start_low",
     "kind": "start low",
     "default": "house.start_low",
     "label": "Start at the lowest step",
     "help": "A toggle click on its wall switch starts the light at the lowest step. Off, or by day: it comes on as it was.",
     "section": "steps",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "lights",
     "kind": "light settings",
     "default": {},
     "label": "Lights",
     "help": "A dimmable light’s own double-click steps and start-low, turned on by its wall switch.",
     "section": "steps",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    }
   ],
   "new_inputs": [],
   "recipe_from": {
    "id": "wall_switch",
    "name": "Wall switch",
    "library": true
   },
   "chip_inputs": {
    "switch.buttons/settings/buttons": "buttons",
    "switch.buttons/settings/devices": "devices",
    "switch.buttons/settings/steps": "steps",
    "switch.buttons/settings/start_low": "start_low"
   },
   "also": {},
   "cycle": null,
   "pw": [],
   "switch_on": null,
   "replaced": "",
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
    "light.fixture_counter_led": "Kitchen Sink LED",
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
   "has_trips": false,
   "own_steps": null,
   "row_problems": {},
   "steps": [
    {
     "kw": "WHEN",
     "kw_cls": "kw when",
     "parts": [
      {
       "text": "Staircase Down Switch",
       "cls": "chip sn"
      },
      {
       "text": "·",
       "cls": "w"
      },
      {
       "text": "top left",
       "cls": "chip"
      },
      {
       "text": "is pressed",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "switch.1.when"
     ],
     "at": ""
    },
    {
     "kw": "BLOCK",
     "kw_cls": "kw blk",
     "parts": [
      {
       "text": "Button",
       "cls": ""
      },
      {
       "text": "— single click",
       "cls": "w"
      }
     ],
     "note": "Reads the click types from the device; reacts at once.",
     "ind": false,
     "ids": [
      "switch.1.button"
     ],
     "at": ""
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
       "cls": "chip lt",
       "edit": {
        "id": "switch.1.single",
        "path": "action/targets",
        "kind": "entities",
        "role": "light"
       }
      },
      {
       "text": "Kitchen Sink LED",
       "cls": "chip lt",
       "edit": {
        "id": "switch.1.single",
        "path": "action/targets",
        "kind": "entities",
        "role": "light"
       }
      },
      {
       "text": "off",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": true,
     "ids": [
      "switch.1.single"
     ],
     "at": "switch.1.button/single"
    },
    {
     "kw": "WHEN",
     "kw_cls": "kw when",
     "parts": [
      {
       "text": "Staircase Down Switch",
       "cls": "chip sn"
      },
      {
       "text": "·",
       "cls": "w"
      },
      {
       "text": "bottom left",
       "cls": "chip"
      },
      {
       "text": "is pressed",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "switch.2.when"
     ],
     "at": ""
    },
    {
     "kw": "BLOCK",
     "kw_cls": "kw blk",
     "parts": [
      {
       "text": "Button",
       "cls": ""
      },
      {
       "text": "— single or double click",
       "cls": "w"
      }
     ],
     "note": "Reads the click types from the device; reacts at once.",
     "ind": false,
     "ids": [
      "switch.2.button"
     ],
     "at": ""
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
       "text": "toggle",
       "cls": "w"
      },
      {
       "text": "Kitchen LED",
       "cls": "chip lt",
       "edit": {
        "id": "switch.2.single",
        "path": "action/targets",
        "kind": "entities",
        "role": "light"
       }
      }
     ],
     "note": "",
     "ind": true,
     "ids": [
      "switch.2.single"
     ],
     "at": "switch.2.button/single"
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
       "cls": "chip lt",
       "edit": {
        "id": "switch.2.double",
        "path": "action/targets",
        "kind": "entities",
        "role": "light"
       }
      },
      {
       "text": "next of",
       "cls": "w"
      },
      {
       "text": "5 %",
       "cls": "chip num"
      },
      {
       "text": "25 %",
       "cls": "chip num"
      },
      {
       "text": "50 %",
       "cls": "chip num"
      },
      {
       "text": "75 %",
       "cls": "chip num"
      },
      {
       "text": "100 %",
       "cls": "chip num"
      },
      {
       "text": "and back down",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": true,
     "ids": [
      "switch.2.double"
     ],
     "at": "switch.2.button/double"
    },
    {
     "kw": "WHEN",
     "kw_cls": "kw when",
     "parts": [
      {
       "text": "Staircase Down Switch",
       "cls": "chip sn"
      },
      {
       "text": "·",
       "cls": "w"
      },
      {
       "text": "bottom right",
       "cls": "chip"
      },
      {
       "text": "is pressed",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "switch.3.when"
     ],
     "at": ""
    },
    {
     "kw": "BLOCK",
     "kw_cls": "kw blk",
     "parts": [
      {
       "text": "Button",
       "cls": ""
      },
      {
       "text": "— single or double click",
       "cls": "w"
      }
     ],
     "note": "Reads the click types from the device; reacts at once.",
     "ind": false,
     "ids": [
      "switch.3.button"
     ],
     "at": ""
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
       "text": "toggle",
       "cls": "w"
      },
      {
       "text": "Staircase LED",
       "cls": "chip lt",
       "edit": {
        "id": "switch.3.single",
        "path": "action/targets",
        "kind": "entities",
        "role": "light"
       }
      }
     ],
     "note": "",
     "ind": true,
     "ids": [
      "switch.3.single"
     ],
     "at": "switch.3.button/single"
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
       "cls": "chip lt",
       "edit": {
        "id": "switch.3.double",
        "path": "action/targets",
        "kind": "entities",
        "role": "light"
       }
      },
      {
       "text": "next of",
       "cls": "w"
      },
      {
       "text": "5 %",
       "cls": "chip num"
      },
      {
       "text": "25 %",
       "cls": "chip num"
      },
      {
       "text": "50 %",
       "cls": "chip num"
      },
      {
       "text": "75 %",
       "cls": "chip num"
      },
      {
       "text": "100 %",
       "cls": "chip num"
      },
      {
       "text": "and back down",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": true,
     "ids": [
      "switch.3.double"
     ],
     "at": "switch.3.button/double"
    }
   ],
   "rows": [
    {
     "id": "switch.1.when",
     "kind": "when",
     "triggers": [
      {
       "kind": "button",
       "device_id": "dev1",
       "topic": "zigbee2mqtt/Staircase Down Switch/action",
       "button": "Top left"
      }
     ]
    },
    {
     "id": "switch.1.button",
     "kind": "block",
     "block": "button",
     "settings": {
      "device_id": "dev1",
      "topic": "zigbee2mqtt/Staircase Down Switch/action",
      "button": "Top left",
      "clicks": {
       "single": {
        "do": "off",
        "targets": [
         "light.kitchen_led",
         "light.fixture_counter_led"
        ]
       }
      }
     },
     "branches": {
      "single": [
       {
        "id": "switch.1.single",
        "kind": "then",
        "action": {
         "kind": "turn_off",
         "targets": [
          "light.kitchen_led",
          "light.fixture_counter_led"
         ]
        }
       }
      ]
     }
    },
    {
     "id": "switch.2.when",
     "kind": "when",
     "triggers": [
      {
       "kind": "button",
       "device_id": "dev1",
       "topic": "zigbee2mqtt/Staircase Down Switch/action",
       "button": "Bottom left"
      }
     ]
    },
    {
     "id": "switch.2.button",
     "kind": "block",
     "block": "button",
     "settings": {
      "device_id": "dev1",
      "topic": "zigbee2mqtt/Staircase Down Switch/action",
      "button": "Bottom left",
      "clicks": {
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
      }
     },
     "branches": {
      "single": [
       {
        "id": "switch.2.single",
        "kind": "then",
        "action": {
         "kind": "toggle",
         "targets": [
          "light.kitchen_led"
         ]
        }
       }
      ],
      "double": [
       {
        "id": "switch.2.double",
        "kind": "then",
        "action": {
         "kind": "step",
         "targets": [
          "light.kitchen_led"
         ]
        }
       }
      ]
     }
    },
    {
     "id": "switch.3.when",
     "kind": "when",
     "triggers": [
      {
       "kind": "button",
       "device_id": "dev1",
       "topic": "zigbee2mqtt/Staircase Down Switch/action",
       "button": "Bottom right"
      }
     ]
    },
    {
     "id": "switch.3.button",
     "kind": "block",
     "block": "button",
     "settings": {
      "device_id": "dev1",
      "topic": "zigbee2mqtt/Staircase Down Switch/action",
      "button": "Bottom right",
      "clicks": {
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
     "branches": {
      "single": [
       {
        "id": "switch.3.single",
        "kind": "then",
        "action": {
         "kind": "toggle",
         "targets": [
          "light.staircase_led"
         ]
        }
       }
      ],
      "double": [
       {
        "id": "switch.3.double",
        "kind": "then",
        "action": {
         "kind": "step",
         "targets": [
          "light.staircase_led"
         ]
        }
       }
      ]
     }
    }
   ],
   "recipe_note": "Made from the Wall switch recipe. Change a step and this becomes your own copy; the recipe and other automations made from it don’t change.",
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
        "light.fixture_counter_led"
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
   "made_for_ha": [],
   "house_brightness": {
    "day": 70,
    "evening": 30,
    "night": 10
   },
   "house_from": [
    "steps",
    "start_low"
   ]
  },
  "bath_fan": {
   "sections": [
    {
     "key": "devices",
     "title": "Devices",
     "sub": "",
     "inputs": [
      {
       "key": "fan",
       "kind": "fan",
       "default": null,
       "label": "Fan",
       "help": "",
       "section": "devices",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "humidity",
       "kind": "sensor",
       "default": null,
       "label": "Humidity",
       "help": "",
       "section": "devices",
       "optional": true,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "light",
       "kind": "light",
       "default": null,
       "label": "The room’s light",
       "help": "its going off starts the clear-the-air countdown",
       "section": "devices",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      }
     ]
    },
    {
     "key": "turn_on",
     "title": "Turn on",
     "sub": "either way, or both",
     "inputs": [
      {
       "key": "by_hand",
       "kind": "on/off",
       "default": true,
       "label": "By hand",
       "help": "The wall switch or the fan itself. Roomwise then only decides when to turn it off.",
       "section": "turn_on",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "auto_rise_by",
       "kind": "percent",
       "default": 8,
       "label": "Rises by",
       "help": "A bath or shower. The humidity from before the rise is remembered.",
       "section": "turn_on",
       "optional": false,
       "placeholder": null,
       "pair": "auto_within_s",
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "auto_within_s",
       "kind": "seconds",
       "default": 600,
       "label": "Within",
       "help": "",
       "section": "turn_on",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "auto_level",
       "kind": "percent",
       "default": 75,
       "label": "Or reaches",
       "help": "Either can be off: set it to 0.",
       "section": "turn_on",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      }
     ]
    },
    {
     "key": "turn_off",
     "title": "Turn off",
     "sub": "the rule depends on how it came on",
     "inputs": [
      {
       "key": "margin",
       "kind": "percent",
       "default": 5,
       "label": "Back to before, plus",
       "help": "Off when the humidity is back to where it was before, plus a margin — it never gets quite back.",
       "section": "turn_off",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "after_s",
       "kind": "seconds",
       "default": 900,
       "label": "After the light goes off",
       "help": "Light never on: counted from when the fan started. Light on again: the countdown waits.",
       "section": "turn_off",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": 1,
       "options": [],
       "per_light": false
      },
      {
       "key": "max_s",
       "kind": "seconds",
       "default": 3600,
       "label": "At most, whatever the rule",
       "help": "So a light left on can’t run the fan for ever.",
       "section": "turn_off",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": 1,
       "options": [],
       "per_light": false
      },
      {
       "key": "handover_by",
       "kind": "percent",
       "default": null,
       "label": "Counts as a real rise from",
       "help": "That hands over to the humidity rule. Smaller changes, like a person in a small room, are ignored. Same as the automatic-on rise unless changed.",
       "section": "turn_off",
       "optional": true,
       "placeholder": null,
       "pair": "handover_within_s",
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "handover_within_s",
       "kind": "seconds",
       "default": null,
       "label": "Within",
       "help": "",
       "section": "turn_off",
       "optional": true,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "start_event",
       "kind": "trigger",
       "default": null,
       "label": "Count down from",
       "help": "Empty: the light goes off.",
       "section": "turn_off",
       "optional": true,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "on_light_back",
       "kind": "choice",
       "default": "cancel",
       "label": "The light on again",
       "help": "",
       "section": "turn_off",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [
        "cancel",
        "restart"
       ],
       "per_light": false
      }
     ]
    }
   ],
   "inputs": [
    {
     "key": "fan",
     "kind": "fan",
     "default": null,
     "label": "Fan",
     "help": "",
     "section": "devices",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "humidity",
     "kind": "sensor",
     "default": null,
     "label": "Humidity",
     "help": "",
     "section": "devices",
     "optional": true,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "light",
     "kind": "light",
     "default": null,
     "label": "The room’s light",
     "help": "its going off starts the clear-the-air countdown",
     "section": "devices",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "by_hand",
     "kind": "on/off",
     "default": true,
     "label": "By hand",
     "help": "The wall switch or the fan itself. Roomwise then only decides when to turn it off.",
     "section": "turn_on",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "auto_rise_by",
     "kind": "percent",
     "default": 8,
     "label": "Rises by",
     "help": "A bath or shower. The humidity from before the rise is remembered.",
     "section": "turn_on",
     "optional": false,
     "placeholder": null,
     "pair": "auto_within_s",
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "auto_within_s",
     "kind": "seconds",
     "default": 600,
     "label": "Within",
     "help": "",
     "section": "turn_on",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "auto_level",
     "kind": "percent",
     "default": 75,
     "label": "Or reaches",
     "help": "Either can be off: set it to 0.",
     "section": "turn_on",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "margin",
     "kind": "percent",
     "default": 5,
     "label": "Back to before, plus",
     "help": "Off when the humidity is back to where it was before, plus a margin — it never gets quite back.",
     "section": "turn_off",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "after_s",
     "kind": "seconds",
     "default": 900,
     "label": "After the light goes off",
     "help": "Light never on: counted from when the fan started. Light on again: the countdown waits.",
     "section": "turn_off",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": 1,
     "options": [],
     "per_light": false
    },
    {
     "key": "max_s",
     "kind": "seconds",
     "default": 3600,
     "label": "At most, whatever the rule",
     "help": "So a light left on can’t run the fan for ever.",
     "section": "turn_off",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": 1,
     "options": [],
     "per_light": false
    },
    {
     "key": "handover_by",
     "kind": "percent",
     "default": null,
     "label": "Counts as a real rise from",
     "help": "That hands over to the humidity rule. Smaller changes, like a person in a small room, are ignored. Same as the automatic-on rise unless changed.",
     "section": "turn_off",
     "optional": true,
     "placeholder": null,
     "pair": "handover_within_s",
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "handover_within_s",
     "kind": "seconds",
     "default": null,
     "label": "Within",
     "help": "",
     "section": "turn_off",
     "optional": true,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "start_event",
     "kind": "trigger",
     "default": null,
     "label": "Count down from",
     "help": "Empty: the light goes off.",
     "section": "turn_off",
     "optional": true,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "on_light_back",
     "kind": "choice",
     "default": "cancel",
     "label": "The light on again",
     "help": "",
     "section": "turn_off",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [
      "cancel",
      "restart"
     ],
     "per_light": false
    }
   ],
   "new_inputs": [],
   "recipe_from": {
    "id": "fan",
    "name": "Fan",
    "library": true
   },
   "chip_inputs": {
    "fan.when/triggers/0/entity": "fan",
    "fan.when/triggers/1/entity": "humidity",
    "fan.when/triggers/1/by": "auto_rise_by",
    "fan.when/triggers/1/within_s": "auto_within_s",
    "fan.when/triggers/2/entity": "humidity",
    "fan.when/triggers/2/above": "auto_level",
    "fan.then/action/targets": "fan",
    "fan.rule/settings/fan": "fan",
    "fan.rule/settings/humidity": "humidity",
    "fan.rule/settings/light": "light",
    "fan.rule/settings/name": "automation_name",
    "fan.rule/settings/by_hand": "by_hand",
    "fan.rule/settings/auto_rise_by": "auto_rise_by",
    "fan.rule/settings/auto_within_s": "auto_within_s",
    "fan.rule/settings/auto_level": "auto_level",
    "fan.rule/settings/margin": "margin",
    "fan.rule/settings/after_s": "after_s",
    "fan.rule/settings/max_s": "max_s",
    "fan.rule/settings/handover_by": "handover_by",
    "fan.rule/settings/handover_within_s": "handover_within_s",
    "fan.rule/settings/start_event": "start_event",
    "fan.rule/settings/on_light_back": "on_light_back",
    "fan.rise/action/targets": "fan",
    "fan.by_hand/action/targets": "fan",
    "fan.at_most/action/targets": "fan"
   },
   "also": {},
   "cycle": null,
   "pw": [],
   "switch_on": null,
   "replaced": "",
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
   "has_trips": false,
   "own_steps": null,
   "row_problems": {},
   "steps": [
    {
     "kw": "WHEN",
     "kw_cls": "kw when",
     "parts": [
      {
       "text": "Bathroom fan",
       "cls": "chip fn",
       "edit": {
        "id": "fan.when",
        "path": "triggers/0/entity",
        "kind": "entity",
        "role": "plug"
       }
      },
      {
       "text": "is turned on by hand",
       "cls": "w"
      },
      {
       "text": "· or",
       "cls": "w"
      },
      {
       "text": "Bathroom Temp Sensor",
       "cls": "chip sn",
       "edit": {
        "id": "fan.when",
        "path": "triggers/1/entity",
        "kind": "entity",
        "role": "humidity"
       }
      },
      {
       "text": "rises",
       "cls": "w"
      },
      {
       "text": "8 %",
       "cls": "chip num",
       "edit": {
        "id": "fan.when",
        "path": "triggers/1/by",
        "kind": "number",
        "unit": "%",
        "scale": 1,
        "int": true,
        "min": 1,
        "max": 100
       }
      },
      {
       "text": "within",
       "cls": "w"
      },
      {
       "text": "10 min",
       "cls": "chip num",
       "edit": {
        "id": "fan.when",
        "path": "triggers/1/within_s",
        "kind": "number",
        "unit": "min",
        "scale": 60
       }
      },
      {
       "text": "· or",
       "cls": "w"
      },
      {
       "text": "Bathroom Temp Sensor",
       "cls": "chip sn",
       "edit": {
        "id": "fan.when",
        "path": "triggers/2/entity",
        "kind": "entity",
        "role": "humidity"
       }
      },
      {
       "text": "reaches",
       "cls": "w"
      },
      {
       "text": "75 %",
       "cls": "chip num",
       "edit": {
        "id": "fan.when",
        "path": "triggers/2/above",
        "kind": "number",
        "unit": "%",
        "scale": 1,
        "int": true,
        "min": 1,
        "max": 100
       }
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "fan.when"
     ],
     "at": ""
    },
    {
     "kw": "THEN",
     "kw_cls": "kw then",
     "parts": [
      {
       "text": "Bathroom fan",
       "cls": "chip fn",
       "edit": {
        "id": "fan.then",
        "path": "action/targets",
        "kind": "entities",
        "role": "plug"
       }
      },
      {
       "text": "on",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "fan.if_rose",
      "fan.then"
     ],
     "at": ""
    },
    {
     "kw": "BLOCK",
     "kw_cls": "kw blk",
     "parts": [
      {
       "text": "Fan off rule",
       "cls": ""
      },
      {
       "text": "— which way did it come on?",
       "cls": "w"
      }
     ],
     "note": "Remembers the humidity from before a rise, and when the light went off, through a restart.",
     "ind": false,
     "ids": [
      "fan.rule"
     ],
     "at": ""
    },
    {
     "kw": "rise",
     "kw_cls": "kw br",
     "parts": [
      {
       "text": "then off at the humidity before",
       "cls": "w"
      },
      {
       "text": "+5 %",
       "cls": "chip num",
       "edit": {
        "id": "fan.rule",
        "path": "settings/margin",
        "kind": "number",
        "unit": "%",
        "scale": 1,
        "int": true,
        "min": 0,
        "max": null
       }
      }
     ],
     "note": "",
     "ind": true,
     "ids": [
      "fan.rise"
     ],
     "at": "fan.rule/rise"
    },
    {
     "kw": "by hand",
     "kw_cls": "kw br",
     "parts": [
      {
       "text": "then off",
       "cls": "w"
      },
      {
       "text": "15 min",
       "cls": "chip num",
       "edit": {
        "id": "fan.rule",
        "path": "settings/after_s",
        "kind": "number",
        "unit": "min",
        "scale": 60
       }
      },
      {
       "text": "after",
       "cls": "w"
      },
      {
       "text": "Bathroom LED",
       "cls": "chip lt",
       "edit": {
        "id": "fan.rule",
        "path": "settings/light",
        "kind": "entity",
        "role": "light"
       }
      },
      {
       "text": "goes off",
       "cls": "w"
      },
      {
       "text": "· light never on: after the fan started",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": true,
     "ids": [
      "fan.by_hand"
     ],
     "at": "fan.rule/by_hand"
    },
    {
     "kw": "at most",
     "kw_cls": "kw br",
     "parts": [
      {
       "text": "then off after",
       "cls": "w"
      },
      {
       "text": "60 min",
       "cls": "chip num",
       "edit": {
        "id": "fan.rule",
        "path": "settings/max_s",
        "kind": "number",
        "unit": "min",
        "scale": 60
       }
      },
      {
       "text": "whatever the rule",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": true,
     "ids": [
      "fan.at_most"
     ],
     "at": "fan.rule/at_most"
    }
   ],
   "rows": [
    {
     "id": "fan.when",
     "kind": "when",
     "triggers": [
      {
       "kind": "state",
       "entity": "switch.bath_fan",
       "to": "on",
       "by_hand": true
      },
      {
       "kind": "rise",
       "entity": "sensor.bath_humidity",
       "by": 8,
       "within_s": 600
      },
      {
       "kind": "level",
       "entity": "sensor.bath_humidity",
       "above": 75
      }
     ]
    },
    {
     "id": "fan.if_rose",
     "kind": "if",
     "condition": {
      "kind": "trigger",
      "triggers": [
       "rise",
       "level"
      ]
     }
    },
    {
     "id": "fan.then",
     "kind": "then",
     "action": {
      "kind": "turn_on",
      "targets": [
       "switch.bath_fan"
      ]
     },
     "settings": {
      "holds": true
     }
    },
    {
     "id": "fan.rule",
     "kind": "block",
     "block": "fan_rule",
     "settings": {
      "fan": "switch.bath_fan",
      "humidity": "sensor.bath_humidity",
      "light": "light.bath_led",
      "name": "Bath fan",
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
     "branches": {
      "rise": [
       {
        "id": "fan.rise",
        "kind": "then",
        "action": {
         "kind": "turn_off",
         "targets": [
          "switch.bath_fan"
         ]
        },
        "settings": {
         "holds": true
        }
       }
      ],
      "by_hand": [
       {
        "id": "fan.by_hand",
        "kind": "then",
        "action": {
         "kind": "turn_off",
         "targets": [
          "switch.bath_fan"
         ]
        },
        "settings": {
         "holds": true
        }
       }
      ],
      "at_most": [
       {
        "id": "fan.at_most",
        "kind": "then",
        "action": {
         "kind": "turn_off",
         "targets": [
          "switch.bath_fan"
         ]
        },
        "settings": {
         "holds": true
        }
       }
      ]
     }
    }
   ],
   "recipe_note": "Made from the Fan recipe. Change a step and this becomes your own copy; the recipe and other automations made from it don’t change.",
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
   "made_for_ha": [],
   "house_brightness": {
    "day": 70,
    "evening": 30,
    "night": 10
   },
   "house_from": []
  },
  "bathroom_switches": {
   "sections": [
    {
     "key": "buttons",
     "title": "Buttons",
     "sub": "press one on the wall to find it here",
     "inputs": [
      {
       "key": "devices",
       "kind": "switches",
       "default": [],
       "label": "Switch",
       "help": "",
       "section": "buttons",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "buttons",
       "kind": "buttons",
       "default": {},
       "label": "Buttons",
       "help": "",
       "section": "buttons",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      }
     ]
    },
    {
     "key": "steps",
     "title": "Dimmable lights",
     "sub": "where a light starts when this switch turns it on, and what a double click does",
     "inputs": [
      {
       "key": "steps",
       "kind": "brightness steps",
       "default": "house.steps",
       "label": "Steps",
       "help": "Each double click moves one step: up to the top, then back down. The light has to be on. 2 to 6 steps.",
       "section": "steps",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "start_low",
       "kind": "start low",
       "default": "house.start_low",
       "label": "Start at the lowest step",
       "help": "A toggle click on its wall switch starts the light at the lowest step. Off, or by day: it comes on as it was.",
       "section": "steps",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "lights",
       "kind": "light settings",
       "default": {},
       "label": "Lights",
       "help": "A dimmable light’s own double-click steps and start-low, turned on by its wall switch.",
       "section": "steps",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      }
     ]
    }
   ],
   "inputs": [
    {
     "key": "devices",
     "kind": "switches",
     "default": [],
     "label": "Switch",
     "help": "",
     "section": "buttons",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "buttons",
     "kind": "buttons",
     "default": {},
     "label": "Buttons",
     "help": "",
     "section": "buttons",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "steps",
     "kind": "brightness steps",
     "default": "house.steps",
     "label": "Steps",
     "help": "Each double click moves one step: up to the top, then back down. The light has to be on. 2 to 6 steps.",
     "section": "steps",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "start_low",
     "kind": "start low",
     "default": "house.start_low",
     "label": "Start at the lowest step",
     "help": "A toggle click on its wall switch starts the light at the lowest step. Off, or by day: it comes on as it was.",
     "section": "steps",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "lights",
     "kind": "light settings",
     "default": {},
     "label": "Lights",
     "help": "A dimmable light’s own double-click steps and start-low, turned on by its wall switch.",
     "section": "steps",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    }
   ],
   "new_inputs": [],
   "recipe_from": {
    "id": "wall_switch",
    "name": "Wall switch",
    "library": true
   },
   "chip_inputs": {
    "switch.buttons/settings/buttons": "buttons",
    "switch.buttons/settings/devices": "devices",
    "switch.buttons/settings/steps": "steps",
    "switch.buttons/settings/start_low": "start_low"
   },
   "also": {},
   "cycle": null,
   "pw": [],
   "switch_on": null,
   "replaced": "",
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
   "has_trips": false,
   "own_steps": null,
   "row_problems": {},
   "steps": [
    {
     "kw": "WHEN",
     "kw_cls": "kw when",
     "parts": [
      {
       "text": "Bathroom Inside Switch",
       "cls": "chip sn"
      },
      {
       "text": "·",
       "cls": "w"
      },
      {
       "text": "top",
       "cls": "chip"
      },
      {
       "text": "is pressed",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "switch.1.when"
     ],
     "at": ""
    },
    {
     "kw": "BLOCK",
     "kw_cls": "kw blk",
     "parts": [
      {
       "text": "Button",
       "cls": ""
      },
      {
       "text": "— single click",
       "cls": "w"
      }
     ],
     "note": "Reads the click types from the device; reacts at once.",
     "ind": false,
     "ids": [
      "switch.1.button"
     ],
     "at": ""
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
       "text": "toggle",
       "cls": "w"
      },
      {
       "text": "Bathroom Ceiling Light",
       "cls": "chip lt",
       "edit": {
        "id": "switch.1.single",
        "path": "action/targets",
        "kind": "entities",
        "role": "light"
       }
      }
     ],
     "note": "",
     "ind": true,
     "ids": [
      "switch.1.single"
     ],
     "at": "switch.1.button/single"
    },
    {
     "kw": "WHEN",
     "kw_cls": "kw when",
     "parts": [
      {
       "text": "Bathroom Inside Switch",
       "cls": "chip sn"
      },
      {
       "text": "·",
       "cls": "w"
      },
      {
       "text": "bottom",
       "cls": "chip"
      },
      {
       "text": "is pressed",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "switch.2.when"
     ],
     "at": ""
    },
    {
     "kw": "BLOCK",
     "kw_cls": "kw blk",
     "parts": [
      {
       "text": "Button",
       "cls": ""
      },
      {
       "text": "— single or double click",
       "cls": "w"
      }
     ],
     "note": "Reads the click types from the device; reacts at once.",
     "ind": false,
     "ids": [
      "switch.2.button"
     ],
     "at": ""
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
       "text": "toggle",
       "cls": "w"
      },
      {
       "text": "Bathroom LED",
       "cls": "chip lt",
       "edit": {
        "id": "switch.2.single",
        "path": "action/targets",
        "kind": "entities",
        "role": "light"
       }
      },
      {
       "text": "Mirror LED",
       "cls": "chip lt",
       "edit": {
        "id": "switch.2.single",
        "path": "action/targets",
        "kind": "entities",
        "role": "light"
       }
      }
     ],
     "note": "",
     "ind": true,
     "ids": [
      "switch.2.single"
     ],
     "at": "switch.2.button/single"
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
       "cls": "chip lt",
       "edit": {
        "id": "switch.2.double",
        "path": "action/targets",
        "kind": "entities",
        "role": "light"
       }
      },
      {
       "text": "next of",
       "cls": "w"
      },
      {
       "text": "5 %",
       "cls": "chip num"
      },
      {
       "text": "25 %",
       "cls": "chip num"
      },
      {
       "text": "50 %",
       "cls": "chip num"
      },
      {
       "text": "75 %",
       "cls": "chip num"
      },
      {
       "text": "100 %",
       "cls": "chip num"
      },
      {
       "text": "and back down",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": true,
     "ids": [
      "switch.2.double"
     ],
     "at": "switch.2.button/double"
    },
    {
     "kw": "WHEN",
     "kw_cls": "kw when",
     "parts": [
      {
       "text": "Bathroom Inside Switch",
       "cls": "chip sn"
      },
      {
       "text": "·",
       "cls": "w"
      },
      {
       "text": "right",
       "cls": "chip"
      },
      {
       "text": "is pressed",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "switch.3.when"
     ],
     "at": ""
    },
    {
     "kw": "BLOCK",
     "kw_cls": "kw blk",
     "parts": [
      {
       "text": "Button",
       "cls": ""
      },
      {
       "text": "— single click",
       "cls": "w"
      }
     ],
     "note": "Reads the click types from the device; reacts at once.",
     "ind": false,
     "ids": [
      "switch.3.button"
     ],
     "at": ""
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
       "text": "toggle",
       "cls": "w"
      },
      {
       "text": "Bathroom fan",
       "cls": "chip",
       "edit": {
        "id": "switch.3.single",
        "path": "action/targets",
        "kind": "entities",
        "role": "plug"
       }
      }
     ],
     "note": "",
     "ind": true,
     "ids": [
      "switch.3.single"
     ],
     "at": "switch.3.button/single"
    }
   ],
   "rows": [
    {
     "id": "switch.1.when",
     "kind": "when",
     "triggers": [
      {
       "kind": "button",
       "device_id": "dev2",
       "topic": "zigbee2mqtt/Bathroom Inside Switch/action",
       "button": "Top"
      }
     ]
    },
    {
     "id": "switch.1.button",
     "kind": "block",
     "block": "button",
     "settings": {
      "device_id": "dev2",
      "topic": "zigbee2mqtt/Bathroom Inside Switch/action",
      "button": "Top",
      "clicks": {
       "single": {
        "do": "toggle",
        "targets": [
         "light.bath_ceiling"
        ]
       }
      }
     },
     "branches": {
      "single": [
       {
        "id": "switch.1.single",
        "kind": "then",
        "action": {
         "kind": "toggle",
         "targets": [
          "light.bath_ceiling"
         ]
        }
       }
      ]
     }
    },
    {
     "id": "switch.2.when",
     "kind": "when",
     "triggers": [
      {
       "kind": "button",
       "device_id": "dev2",
       "topic": "zigbee2mqtt/Bathroom Inside Switch/action",
       "button": "Bottom"
      }
     ]
    },
    {
     "id": "switch.2.button",
     "kind": "block",
     "block": "button",
     "settings": {
      "device_id": "dev2",
      "topic": "zigbee2mqtt/Bathroom Inside Switch/action",
      "button": "Bottom",
      "clicks": {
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
      }
     },
     "branches": {
      "single": [
       {
        "id": "switch.2.single",
        "kind": "then",
        "action": {
         "kind": "toggle",
         "targets": [
          "light.bath_led",
          "light.mirror_led"
         ]
        }
       }
      ],
      "double": [
       {
        "id": "switch.2.double",
        "kind": "then",
        "action": {
         "kind": "step",
         "targets": [
          "light.bath_led"
         ]
        }
       }
      ]
     }
    },
    {
     "id": "switch.3.when",
     "kind": "when",
     "triggers": [
      {
       "kind": "button",
       "device_id": "dev2",
       "topic": "zigbee2mqtt/Bathroom Inside Switch/action",
       "button": "Right"
      }
     ]
    },
    {
     "id": "switch.3.button",
     "kind": "block",
     "block": "button",
     "settings": {
      "device_id": "dev2",
      "topic": "zigbee2mqtt/Bathroom Inside Switch/action",
      "button": "Right",
      "clicks": {
       "single": {
        "do": "toggle",
        "targets": [
         "switch.bath_fan"
        ]
       }
      }
     },
     "branches": {
      "single": [
       {
        "id": "switch.3.single",
        "kind": "then",
        "action": {
         "kind": "toggle",
         "targets": [
          "switch.bath_fan"
         ]
        }
       }
      ]
     }
    }
   ],
   "recipe_note": "Made from the Wall switch recipe. Change a step and this becomes your own copy; the recipe and other automations made from it don’t change.",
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
   "made_for_ha": [],
   "house_brightness": {
    "day": 70,
    "evening": 30,
    "night": 10
   },
   "house_from": [
    "steps",
    "start_low"
   ]
  },
  "toilet_fan": {
   "sections": [
    {
     "key": "devices",
     "title": "Devices",
     "sub": "",
     "inputs": [
      {
       "key": "fan",
       "kind": "fan",
       "default": null,
       "label": "Fan",
       "help": "",
       "section": "devices",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "humidity",
       "kind": "sensor",
       "default": null,
       "label": "Humidity",
       "help": "",
       "section": "devices",
       "optional": true,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "light",
       "kind": "light",
       "default": null,
       "label": "The room’s light",
       "help": "its going off starts the clear-the-air countdown",
       "section": "devices",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      }
     ]
    },
    {
     "key": "turn_on",
     "title": "Turn on",
     "sub": "either way, or both",
     "inputs": [
      {
       "key": "by_hand",
       "kind": "on/off",
       "default": true,
       "label": "By hand",
       "help": "The wall switch or the fan itself. Roomwise then only decides when to turn it off.",
       "section": "turn_on",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "auto_rise_by",
       "kind": "percent",
       "default": 8,
       "label": "Rises by",
       "help": "A bath or shower. The humidity from before the rise is remembered.",
       "section": "turn_on",
       "optional": false,
       "placeholder": null,
       "pair": "auto_within_s",
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "auto_within_s",
       "kind": "seconds",
       "default": 600,
       "label": "Within",
       "help": "",
       "section": "turn_on",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "auto_level",
       "kind": "percent",
       "default": 75,
       "label": "Or reaches",
       "help": "Either can be off: set it to 0.",
       "section": "turn_on",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      }
     ]
    },
    {
     "key": "turn_off",
     "title": "Turn off",
     "sub": "the rule depends on how it came on",
     "inputs": [
      {
       "key": "margin",
       "kind": "percent",
       "default": 5,
       "label": "Back to before, plus",
       "help": "Off when the humidity is back to where it was before, plus a margin — it never gets quite back.",
       "section": "turn_off",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "after_s",
       "kind": "seconds",
       "default": 900,
       "label": "After the light goes off",
       "help": "Light never on: counted from when the fan started. Light on again: the countdown waits.",
       "section": "turn_off",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": 1,
       "options": [],
       "per_light": false
      },
      {
       "key": "max_s",
       "kind": "seconds",
       "default": 3600,
       "label": "At most, whatever the rule",
       "help": "So a light left on can’t run the fan for ever.",
       "section": "turn_off",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": 1,
       "options": [],
       "per_light": false
      },
      {
       "key": "handover_by",
       "kind": "percent",
       "default": null,
       "label": "Counts as a real rise from",
       "help": "That hands over to the humidity rule. Smaller changes, like a person in a small room, are ignored. Same as the automatic-on rise unless changed.",
       "section": "turn_off",
       "optional": true,
       "placeholder": null,
       "pair": "handover_within_s",
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "handover_within_s",
       "kind": "seconds",
       "default": null,
       "label": "Within",
       "help": "",
       "section": "turn_off",
       "optional": true,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "start_event",
       "kind": "trigger",
       "default": null,
       "label": "Count down from",
       "help": "Empty: the light goes off.",
       "section": "turn_off",
       "optional": true,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "on_light_back",
       "kind": "choice",
       "default": "cancel",
       "label": "The light on again",
       "help": "",
       "section": "turn_off",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [
        "cancel",
        "restart"
       ],
       "per_light": false
      }
     ]
    }
   ],
   "inputs": [
    {
     "key": "fan",
     "kind": "fan",
     "default": null,
     "label": "Fan",
     "help": "",
     "section": "devices",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "humidity",
     "kind": "sensor",
     "default": null,
     "label": "Humidity",
     "help": "",
     "section": "devices",
     "optional": true,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "light",
     "kind": "light",
     "default": null,
     "label": "The room’s light",
     "help": "its going off starts the clear-the-air countdown",
     "section": "devices",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "by_hand",
     "kind": "on/off",
     "default": true,
     "label": "By hand",
     "help": "The wall switch or the fan itself. Roomwise then only decides when to turn it off.",
     "section": "turn_on",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "auto_rise_by",
     "kind": "percent",
     "default": 8,
     "label": "Rises by",
     "help": "A bath or shower. The humidity from before the rise is remembered.",
     "section": "turn_on",
     "optional": false,
     "placeholder": null,
     "pair": "auto_within_s",
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "auto_within_s",
     "kind": "seconds",
     "default": 600,
     "label": "Within",
     "help": "",
     "section": "turn_on",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "auto_level",
     "kind": "percent",
     "default": 75,
     "label": "Or reaches",
     "help": "Either can be off: set it to 0.",
     "section": "turn_on",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "margin",
     "kind": "percent",
     "default": 5,
     "label": "Back to before, plus",
     "help": "Off when the humidity is back to where it was before, plus a margin — it never gets quite back.",
     "section": "turn_off",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "after_s",
     "kind": "seconds",
     "default": 900,
     "label": "After the light goes off",
     "help": "Light never on: counted from when the fan started. Light on again: the countdown waits.",
     "section": "turn_off",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": 1,
     "options": [],
     "per_light": false
    },
    {
     "key": "max_s",
     "kind": "seconds",
     "default": 3600,
     "label": "At most, whatever the rule",
     "help": "So a light left on can’t run the fan for ever.",
     "section": "turn_off",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": 1,
     "options": [],
     "per_light": false
    },
    {
     "key": "handover_by",
     "kind": "percent",
     "default": null,
     "label": "Counts as a real rise from",
     "help": "That hands over to the humidity rule. Smaller changes, like a person in a small room, are ignored. Same as the automatic-on rise unless changed.",
     "section": "turn_off",
     "optional": true,
     "placeholder": null,
     "pair": "handover_within_s",
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "handover_within_s",
     "kind": "seconds",
     "default": null,
     "label": "Within",
     "help": "",
     "section": "turn_off",
     "optional": true,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "start_event",
     "kind": "trigger",
     "default": null,
     "label": "Count down from",
     "help": "Empty: the light goes off.",
     "section": "turn_off",
     "optional": true,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "on_light_back",
     "kind": "choice",
     "default": "cancel",
     "label": "The light on again",
     "help": "",
     "section": "turn_off",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [
      "cancel",
      "restart"
     ],
     "per_light": false
    }
   ],
   "new_inputs": [],
   "recipe_from": {
    "id": "fan",
    "name": "Fan",
    "library": true
   },
   "chip_inputs": {
    "fan.when/triggers/0/entity": "fan",
    "fan.when/triggers/1/entity": "humidity",
    "fan.when/triggers/1/by": "auto_rise_by",
    "fan.when/triggers/1/within_s": "auto_within_s",
    "fan.when/triggers/2/entity": "humidity",
    "fan.when/triggers/2/above": "auto_level",
    "fan.then/action/targets": "fan",
    "fan.rule/settings/fan": "fan",
    "fan.rule/settings/humidity": "humidity",
    "fan.rule/settings/light": "light",
    "fan.rule/settings/name": "automation_name",
    "fan.rule/settings/by_hand": "by_hand",
    "fan.rule/settings/auto_rise_by": "auto_rise_by",
    "fan.rule/settings/auto_within_s": "auto_within_s",
    "fan.rule/settings/auto_level": "auto_level",
    "fan.rule/settings/margin": "margin",
    "fan.rule/settings/after_s": "after_s",
    "fan.rule/settings/max_s": "max_s",
    "fan.rule/settings/handover_by": "handover_by",
    "fan.rule/settings/handover_within_s": "handover_within_s",
    "fan.rule/settings/start_event": "start_event",
    "fan.rule/settings/on_light_back": "on_light_back",
    "fan.rise/action/targets": "fan",
    "fan.by_hand/action/targets": "fan",
    "fan.at_most/action/targets": "fan"
   },
   "also": {},
   "cycle": null,
   "pw": [],
   "switch_on": null,
   "replaced": "",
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
   "has_trips": false,
   "own_steps": null,
   "row_problems": {},
   "steps": [
    {
     "kw": "WHEN",
     "kw_cls": "kw when",
     "parts": [
      {
       "text": "Toilet fan",
       "cls": "chip fn",
       "edit": {
        "id": "fan.when",
        "path": "triggers/0/entity",
        "kind": "entity",
        "role": "plug"
       }
      },
      {
       "text": "is turned on by hand",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "fan.when"
     ],
     "at": ""
    },
    {
     "kw": "BLOCK",
     "kw_cls": "kw blk",
     "parts": [
      {
       "text": "Clear the air",
       "cls": ""
      },
      {
       "text": "— off",
       "cls": "w"
      },
      {
       "text": "15 min",
       "cls": "chip num",
       "edit": {
        "id": "fan.rule",
        "path": "settings/after_s",
        "kind": "number",
        "unit": "min",
        "scale": 60
       }
      },
      {
       "text": "after",
       "cls": "w"
      },
      {
       "text": "Toilet LED",
       "cls": "chip lt",
       "edit": {
        "id": "fan.rule",
        "path": "settings/light",
        "kind": "entity",
        "role": "light"
       }
      },
      {
       "text": "goes off",
       "cls": "w"
      }
     ],
     "note": "Light never on: counted from when the fan started. Remembers when it ends, through a restart.",
     "ind": false,
     "ids": [
      "fan.rule"
     ],
     "at": ""
    },
    {
     "kw": "at most",
     "kw_cls": "kw br",
     "parts": [
      {
       "text": "then off after",
       "cls": "w"
      },
      {
       "text": "60 min",
       "cls": "chip num",
       "edit": {
        "id": "fan.rule",
        "path": "settings/max_s",
        "kind": "number",
        "unit": "min",
        "scale": 60
       }
      }
     ],
     "note": "",
     "ind": true,
     "ids": [
      "fan.at_most"
     ],
     "at": "fan.rule/at_most"
    },
    {
     "kw": "done",
     "kw_cls": "kw br",
     "parts": [
      {
       "text": "then",
       "cls": "w"
      },
      {
       "text": "Toilet fan",
       "cls": "chip fn",
       "edit": {
        "id": "fan.by_hand",
        "path": "action/targets",
        "kind": "entities",
        "role": "plug"
       }
      },
      {
       "text": "off",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": true,
     "ids": [
      "fan.by_hand"
     ],
     "at": "fan.rule/by_hand"
    }
   ],
   "rows": [
    {
     "id": "fan.when",
     "kind": "when",
     "triggers": [
      {
       "kind": "state",
       "entity": "switch.toilet_fan",
       "to": "on",
       "by_hand": true
      }
     ]
    },
    {
     "id": "fan.rule",
     "kind": "block",
     "block": "fan_rule",
     "settings": {
      "fan": "switch.toilet_fan",
      "humidity": null,
      "light": "light.toilet_led",
      "name": "Toilet fan",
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
     "branches": {
      "rise": [
       {
        "id": "fan.rise",
        "kind": "then",
        "action": {
         "kind": "turn_off",
         "targets": [
          "switch.toilet_fan"
         ]
        },
        "settings": {
         "holds": true
        }
       }
      ],
      "by_hand": [
       {
        "id": "fan.by_hand",
        "kind": "then",
        "action": {
         "kind": "turn_off",
         "targets": [
          "switch.toilet_fan"
         ]
        },
        "settings": {
         "holds": true
        }
       }
      ],
      "at_most": [
       {
        "id": "fan.at_most",
        "kind": "then",
        "action": {
         "kind": "turn_off",
         "targets": [
          "switch.toilet_fan"
         ]
        },
        "settings": {
         "holds": true
        }
       }
      ]
     }
    }
   ],
   "recipe_note": "Made from the Fan recipe. Change a step and this becomes your own copy; the recipe and other automations made from it don’t change.",
   "form": {
    "fan": "switch.toilet_fan",
    "humidity": null,
    "light": "light.toilet_led",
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
   "made_for_ha": [],
   "house_brightness": {
    "day": 70,
    "evening": 30,
    "night": 10
   },
   "house_from": []
  },
  "toilet_light": {
   "sections": [
    {
     "key": "sensors",
     "title": "Sensors",
     "sub": "",
     "inputs": [
      {
       "key": "sensors",
       "kind": "sensors",
       "default": [],
       "label": "Sees someone",
       "help": "",
       "section": "sensors",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "distance_sensors",
       "kind": "sensors",
       "default": [],
       "label": "Distance",
       "help": "",
       "section": "sensors",
       "optional": true,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "max_distance_m",
       "kind": "metres",
       "default": null,
       "label": "Counts within",
       "help": "Empty or 0 m: any distance.",
       "section": "sensors",
       "optional": true,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      }
     ]
    },
    {
     "key": "lights",
     "title": "Lights",
     "sub": "by time of day",
     "inputs": [
      {
       "key": "lights",
       "kind": "lights by time of day",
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
       "label": "Lights",
       "help": "",
       "section": "lights",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "brightness",
       "kind": "brightness by time of day",
       "default": "house.brightness",
       "label": "Brightness",
       "help": "How bright a dimmable light comes on when this automation turns it on.",
       "section": "lights",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      }
     ]
    },
    {
     "key": "ranges",
     "title": "Distance ranges",
     "sub": "other lights by how far away someone is",
     "inputs": [
      {
       "key": "ranges",
       "kind": "distance ranges",
       "default": [],
       "label": "Ranges",
       "help": "None: the lights above, at any distance within the limit.",
       "section": "ranges",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      }
     ]
    },
    {
     "key": "seen",
     "title": "When someone is seen",
     "sub": "",
     "inputs": [
      {
       "key": "on_after_s",
       "kind": "seconds",
       "default": "house.on_after_s",
       "label": "Turn on after they’ve been seen for",
       "help": "",
       "section": "seen",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "off_after_s",
       "kind": "seconds",
       "default": "house.off_after_s",
       "label": "Turn off when nobody is seen for",
       "help": "",
       "section": "seen",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      }
     ]
    },
    {
     "key": "by_hand",
     "title": "A light turned off by hand",
     "sub": "",
     "inputs": [
      {
       "key": "pause_lights",
       "kind": "lights",
       "default": null,
       "label": "Lights that count",
       "help": "Empty: its own lights.",
       "section": "by_hand",
       "optional": true,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      }
     ]
    },
    {
     "key": "silent",
     "title": "A sensor that stops talking",
     "sub": "",
     "inputs": []
    }
   ],
   "inputs": [
    {
     "key": "sensors",
     "kind": "sensors",
     "default": [],
     "label": "Sees someone",
     "help": "",
     "section": "sensors",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "lights",
     "kind": "lights by time of day",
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
     "label": "Lights",
     "help": "",
     "section": "lights",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "distance_sensors",
     "kind": "sensors",
     "default": [],
     "label": "Distance",
     "help": "",
     "section": "sensors",
     "optional": true,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "max_distance_m",
     "kind": "metres",
     "default": null,
     "label": "Counts within",
     "help": "Empty or 0 m: any distance.",
     "section": "sensors",
     "optional": true,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "ranges",
     "kind": "distance ranges",
     "default": [],
     "label": "Ranges",
     "help": "None: the lights above, at any distance within the limit.",
     "section": "ranges",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "pause_lights",
     "kind": "lights",
     "default": null,
     "label": "Lights that count",
     "help": "Empty: its own lights.",
     "section": "by_hand",
     "optional": true,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "on_after_s",
     "kind": "seconds",
     "default": "house.on_after_s",
     "label": "Turn on after they’ve been seen for",
     "help": "",
     "section": "seen",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "off_after_s",
     "kind": "seconds",
     "default": "house.off_after_s",
     "label": "Turn off when nobody is seen for",
     "help": "",
     "section": "seen",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "brightness",
     "kind": "brightness by time of day",
     "default": "house.brightness",
     "label": "Brightness",
     "help": "How bright a dimmable light comes on when this automation turns it on.",
     "section": "lights",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    }
   ],
   "new_inputs": [],
   "recipe_from": {
    "id": "motion_light",
    "name": "Motion light",
    "library": true
   },
   "chip_inputs": {
    "motion.when/triggers/0/entity": "sensors",
    "motion.when/triggers/1/entity": "distance_sensors",
    "motion.presence/settings/sensors": "sensors",
    "motion.presence/settings/lights": "lights",
    "motion.presence/settings/distance_sensors": "distance_sensors",
    "motion.presence/settings/max_distance_m": "max_distance_m",
    "motion.presence/settings/ranges": "ranges",
    "motion.presence/settings/pause_lights": "pause_lights",
    "motion.presence/settings/on_after_s": "on_after_s",
    "motion.presence/settings/off_after_s": "off_after_s",
    "motion.presence/settings/brightness": "brightness"
   },
   "also": {},
   "cycle": null,
   "pw": [],
   "switch_on": null,
   "replaced": "",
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
   "has_trips": false,
   "own_steps": null,
   "row_problems": {},
   "steps": [
    {
     "kw": "WHEN",
     "kw_cls": "kw when",
     "parts": [
      {
       "text": "Toilet Presence Sensor",
       "cls": "chip sn",
       "edit": {
        "id": "motion.when",
        "path": "triggers/0/entity",
        "kind": "entity",
        "role": "sensor"
       }
      },
      {
       "text": "turns on",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "motion.when"
     ],
     "at": ""
    },
    {
     "kw": "BLOCK",
     "kw_cls": "kw blk",
     "parts": [
      {
       "text": "Presence light",
       "cls": ""
      },
      {
       "text": "—",
       "cls": "w"
      },
      {
       "text": "Toilet LED",
       "cls": "chip lt",
       "edit": {
        "id": "motion.presence",
        "path": "settings/lights",
        "kind": "period_lights"
       }
      },
      {
       "text": "by time of day, off when nobody is seen by",
       "cls": "w"
      },
      {
       "text": "Toilet Presence Sensor",
       "cls": "chip sn",
       "edit": {
        "id": "motion.presence",
        "path": "settings/sensors",
        "kind": "entities",
        "role": "presence"
       }
      }
     ],
     "note": "A light turned off by hand stays off until the room is empty.",
     "ind": false,
     "ids": [
      "motion.presence"
     ],
     "at": ""
    }
   ],
   "rows": [
    {
     "id": "motion.when",
     "kind": "when",
     "triggers": [
      {
       "kind": "state",
       "entity": "binary_sensor.toilet",
       "to": "on"
      }
     ]
    },
    {
     "id": "motion.presence",
     "kind": "block",
     "block": "presence_light",
     "settings": {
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
      "pause_lights": null
     }
    }
   ],
   "recipe_note": "Made from the Motion light recipe. Change a step and this becomes your own copy; the recipe and other automations made from it don’t change.",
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
   "made_for_ha": [],
   "house_brightness": {
    "day": 70,
    "evening": 30,
    "night": 10
   },
   "house_from": [
    "on_after_s",
    "off_after_s",
    "brightness"
   ]
  },
  "hallway_light": {
   "sections": [
    {
     "key": "sensors",
     "title": "Sensors",
     "sub": "",
     "inputs": [
      {
       "key": "sensors",
       "kind": "sensors",
       "default": [],
       "label": "Sees someone",
       "help": "",
       "section": "sensors",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "distance_sensors",
       "kind": "sensors",
       "default": [],
       "label": "Distance",
       "help": "",
       "section": "sensors",
       "optional": true,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "max_distance_m",
       "kind": "metres",
       "default": null,
       "label": "Counts within",
       "help": "Empty or 0 m: any distance.",
       "section": "sensors",
       "optional": true,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      }
     ]
    },
    {
     "key": "lights",
     "title": "Lights",
     "sub": "by time of day",
     "inputs": [
      {
       "key": "lights",
       "kind": "lights by time of day",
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
       "label": "Lights",
       "help": "",
       "section": "lights",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "brightness",
       "kind": "brightness by time of day",
       "default": "house.brightness",
       "label": "Brightness",
       "help": "How bright a dimmable light comes on when this automation turns it on.",
       "section": "lights",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      }
     ]
    },
    {
     "key": "ranges",
     "title": "Distance ranges",
     "sub": "other lights by how far away someone is",
     "inputs": [
      {
       "key": "ranges",
       "kind": "distance ranges",
       "default": [],
       "label": "Ranges",
       "help": "None: the lights above, at any distance within the limit.",
       "section": "ranges",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      }
     ]
    },
    {
     "key": "seen",
     "title": "When someone is seen",
     "sub": "",
     "inputs": [
      {
       "key": "on_after_s",
       "kind": "seconds",
       "default": "house.on_after_s",
       "label": "Turn on after they’ve been seen for",
       "help": "",
       "section": "seen",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "off_after_s",
       "kind": "seconds",
       "default": "house.off_after_s",
       "label": "Turn off when nobody is seen for",
       "help": "",
       "section": "seen",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      }
     ]
    },
    {
     "key": "by_hand",
     "title": "A light turned off by hand",
     "sub": "",
     "inputs": [
      {
       "key": "pause_lights",
       "kind": "lights",
       "default": null,
       "label": "Lights that count",
       "help": "Empty: its own lights.",
       "section": "by_hand",
       "optional": true,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      }
     ]
    },
    {
     "key": "silent",
     "title": "A sensor that stops talking",
     "sub": "",
     "inputs": []
    }
   ],
   "inputs": [
    {
     "key": "sensors",
     "kind": "sensors",
     "default": [],
     "label": "Sees someone",
     "help": "",
     "section": "sensors",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "lights",
     "kind": "lights by time of day",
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
     "label": "Lights",
     "help": "",
     "section": "lights",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "distance_sensors",
     "kind": "sensors",
     "default": [],
     "label": "Distance",
     "help": "",
     "section": "sensors",
     "optional": true,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "max_distance_m",
     "kind": "metres",
     "default": null,
     "label": "Counts within",
     "help": "Empty or 0 m: any distance.",
     "section": "sensors",
     "optional": true,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "ranges",
     "kind": "distance ranges",
     "default": [],
     "label": "Ranges",
     "help": "None: the lights above, at any distance within the limit.",
     "section": "ranges",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "pause_lights",
     "kind": "lights",
     "default": null,
     "label": "Lights that count",
     "help": "Empty: its own lights.",
     "section": "by_hand",
     "optional": true,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "on_after_s",
     "kind": "seconds",
     "default": "house.on_after_s",
     "label": "Turn on after they’ve been seen for",
     "help": "",
     "section": "seen",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "off_after_s",
     "kind": "seconds",
     "default": "house.off_after_s",
     "label": "Turn off when nobody is seen for",
     "help": "",
     "section": "seen",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "brightness",
     "kind": "brightness by time of day",
     "default": "house.brightness",
     "label": "Brightness",
     "help": "How bright a dimmable light comes on when this automation turns it on.",
     "section": "lights",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    }
   ],
   "new_inputs": [],
   "recipe_from": {
    "id": "motion_light",
    "name": "Motion light",
    "library": true
   },
   "chip_inputs": {
    "motion.when/triggers/0/entity": "sensors",
    "motion.when/triggers/1/entity": "distance_sensors",
    "motion.presence/settings/sensors": "sensors",
    "motion.presence/settings/lights": "lights",
    "motion.presence/settings/distance_sensors": "distance_sensors",
    "motion.presence/settings/max_distance_m": "max_distance_m",
    "motion.presence/settings/ranges": "ranges",
    "motion.presence/settings/pause_lights": "pause_lights",
    "motion.presence/settings/on_after_s": "on_after_s",
    "motion.presence/settings/off_after_s": "off_after_s",
    "motion.presence/settings/brightness": "brightness"
   },
   "also": {},
   "cycle": null,
   "pw": [],
   "switch_on": null,
   "replaced": "",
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
   "has_trips": false,
   "own_steps": null,
   "row_problems": {},
   "steps": [
    {
     "kw": "WHEN",
     "kw_cls": "kw when",
     "parts": [
      {
       "text": "Hallway Motion Sensor",
       "cls": "chip sn",
       "edit": {
        "id": "motion.when",
        "path": "triggers/0/entity",
        "kind": "entity",
        "role": "sensor"
       }
      },
      {
       "text": "turns on",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "motion.when"
     ],
     "at": ""
    },
    {
     "kw": "BLOCK",
     "kw_cls": "kw blk",
     "parts": [
      {
       "text": "Presence light",
       "cls": ""
      },
      {
       "text": "—",
       "cls": "w"
      },
      {
       "text": "Hallway LED",
       "cls": "chip lt",
       "edit": {
        "id": "motion.presence",
        "path": "settings/lights",
        "kind": "period_lights"
       }
      },
      {
       "text": "by time of day, off when nobody is seen by",
       "cls": "w"
      },
      {
       "text": "Hallway Motion Sensor",
       "cls": "chip sn",
       "edit": {
        "id": "motion.presence",
        "path": "settings/sensors",
        "kind": "entities",
        "role": "presence"
       }
      }
     ],
     "note": "A light turned off by hand stays off until the room is empty.",
     "ind": false,
     "ids": [
      "motion.presence"
     ],
     "at": ""
    }
   ],
   "rows": [
    {
     "id": "motion.when",
     "kind": "when",
     "triggers": [
      {
       "kind": "state",
       "entity": "binary_sensor.stairs_top",
       "to": "on"
      }
     ]
    },
    {
     "id": "motion.presence",
     "kind": "block",
     "block": "presence_light",
     "settings": {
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
      "pause_lights": null
     }
    }
   ],
   "recipe_note": "Made from the Motion light recipe. Change a step and this becomes your own copy; the recipe and other automations made from it don’t change.",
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
   "made_for_ha": [],
   "house_brightness": {
    "day": 70,
    "evening": 30,
    "night": 10
   },
   "house_from": [
    "on_after_s",
    "off_after_s",
    "brightness"
   ]
  },
  "wardrobe_light": {
   "sections": [
    {
     "key": "sensors",
     "title": "Sensors",
     "sub": "",
     "inputs": [
      {
       "key": "sensors",
       "kind": "sensors",
       "default": [],
       "label": "Sees someone",
       "help": "",
       "section": "sensors",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "distance_sensors",
       "kind": "sensors",
       "default": [],
       "label": "Distance",
       "help": "",
       "section": "sensors",
       "optional": true,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "max_distance_m",
       "kind": "metres",
       "default": null,
       "label": "Counts within",
       "help": "Empty or 0 m: any distance.",
       "section": "sensors",
       "optional": true,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      }
     ]
    },
    {
     "key": "lights",
     "title": "Lights",
     "sub": "by time of day",
     "inputs": [
      {
       "key": "lights",
       "kind": "lights by time of day",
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
       "label": "Lights",
       "help": "",
       "section": "lights",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "brightness",
       "kind": "brightness by time of day",
       "default": "house.brightness",
       "label": "Brightness",
       "help": "How bright a dimmable light comes on when this automation turns it on.",
       "section": "lights",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      }
     ]
    },
    {
     "key": "ranges",
     "title": "Distance ranges",
     "sub": "other lights by how far away someone is",
     "inputs": [
      {
       "key": "ranges",
       "kind": "distance ranges",
       "default": [],
       "label": "Ranges",
       "help": "None: the lights above, at any distance within the limit.",
       "section": "ranges",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      }
     ]
    },
    {
     "key": "seen",
     "title": "When someone is seen",
     "sub": "",
     "inputs": [
      {
       "key": "on_after_s",
       "kind": "seconds",
       "default": "house.on_after_s",
       "label": "Turn on after they’ve been seen for",
       "help": "",
       "section": "seen",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "off_after_s",
       "kind": "seconds",
       "default": "house.off_after_s",
       "label": "Turn off when nobody is seen for",
       "help": "",
       "section": "seen",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      }
     ]
    },
    {
     "key": "by_hand",
     "title": "A light turned off by hand",
     "sub": "",
     "inputs": [
      {
       "key": "pause_lights",
       "kind": "lights",
       "default": null,
       "label": "Lights that count",
       "help": "Empty: its own lights.",
       "section": "by_hand",
       "optional": true,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      }
     ]
    },
    {
     "key": "silent",
     "title": "A sensor that stops talking",
     "sub": "",
     "inputs": []
    }
   ],
   "inputs": [
    {
     "key": "sensors",
     "kind": "sensors",
     "default": [],
     "label": "Sees someone",
     "help": "",
     "section": "sensors",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "lights",
     "kind": "lights by time of day",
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
     "label": "Lights",
     "help": "",
     "section": "lights",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "distance_sensors",
     "kind": "sensors",
     "default": [],
     "label": "Distance",
     "help": "",
     "section": "sensors",
     "optional": true,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "max_distance_m",
     "kind": "metres",
     "default": null,
     "label": "Counts within",
     "help": "Empty or 0 m: any distance.",
     "section": "sensors",
     "optional": true,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "ranges",
     "kind": "distance ranges",
     "default": [],
     "label": "Ranges",
     "help": "None: the lights above, at any distance within the limit.",
     "section": "ranges",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "pause_lights",
     "kind": "lights",
     "default": null,
     "label": "Lights that count",
     "help": "Empty: its own lights.",
     "section": "by_hand",
     "optional": true,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "on_after_s",
     "kind": "seconds",
     "default": "house.on_after_s",
     "label": "Turn on after they’ve been seen for",
     "help": "",
     "section": "seen",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "off_after_s",
     "kind": "seconds",
     "default": "house.off_after_s",
     "label": "Turn off when nobody is seen for",
     "help": "",
     "section": "seen",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "brightness",
     "kind": "brightness by time of day",
     "default": "house.brightness",
     "label": "Brightness",
     "help": "How bright a dimmable light comes on when this automation turns it on.",
     "section": "lights",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    }
   ],
   "new_inputs": [],
   "recipe_from": {
    "id": "motion_light",
    "name": "Motion light",
    "library": true
   },
   "chip_inputs": {
    "motion.when/triggers/0/entity": "sensors",
    "motion.when/triggers/1/entity": "distance_sensors",
    "motion.presence/settings/sensors": "sensors",
    "motion.presence/settings/lights": "lights",
    "motion.presence/settings/distance_sensors": "distance_sensors",
    "motion.presence/settings/max_distance_m": "max_distance_m",
    "motion.presence/settings/ranges": "ranges",
    "motion.presence/settings/pause_lights": "pause_lights",
    "motion.presence/settings/on_after_s": "on_after_s",
    "motion.presence/settings/off_after_s": "off_after_s",
    "motion.presence/settings/brightness": "brightness"
   },
   "also": {},
   "cycle": null,
   "pw": [],
   "switch_on": null,
   "replaced": "",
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
   "has_trips": false,
   "own_steps": null,
   "row_problems": {},
   "steps": [
    {
     "kw": "WHEN",
     "kw_cls": "kw when",
     "parts": [
      {
       "text": "Wardrobe Sensor",
       "cls": "chip sn",
       "edit": {
        "id": "motion.when",
        "path": "triggers/0/entity",
        "kind": "entity",
        "role": "sensor"
       }
      },
      {
       "text": "turns on",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "motion.when"
     ],
     "at": ""
    },
    {
     "kw": "BLOCK",
     "kw_cls": "kw blk",
     "parts": [
      {
       "text": "Presence light",
       "cls": ""
      },
      {
       "text": "—",
       "cls": "w"
      },
      {
       "text": "Wardrobe LED",
       "cls": "chip lt",
       "edit": {
        "id": "motion.presence",
        "path": "settings/lights",
        "kind": "period_lights"
       }
      },
      {
       "text": "by time of day, off when nobody is seen by",
       "cls": "w"
      },
      {
       "text": "Wardrobe Sensor",
       "cls": "chip sn",
       "edit": {
        "id": "motion.presence",
        "path": "settings/sensors",
        "kind": "entities",
        "role": "presence"
       }
      }
     ],
     "note": "A light turned off by hand stays off until the room is empty.",
     "ind": false,
     "ids": [
      "motion.presence"
     ],
     "at": ""
    }
   ],
   "rows": [
    {
     "id": "motion.when",
     "kind": "when",
     "triggers": [
      {
       "kind": "state",
       "entity": "binary_sensor.wardrobe",
       "to": "on"
      }
     ]
    },
    {
     "id": "motion.presence",
     "kind": "block",
     "block": "presence_light",
     "settings": {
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
      "brightness": {
       "day": 75,
       "evening": 25,
       "night": 5
      }
     }
    }
   ],
   "recipe_note": "Made from the Motion light recipe. Change a step and this becomes your own copy; the recipe and other automations made from it don’t change.",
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
   "made_for_ha": [],
   "house_brightness": {
    "day": 70,
    "evening": 30,
    "night": 10
   },
   "house_from": [
    "on_after_s",
    "off_after_s"
   ]
  },
  "gentle_curtains": {
   "sections": [
    {
     "key": "curtains",
     "title": "Curtains",
     "sub": "",
     "inputs": [
      {
       "key": "covers",
       "kind": "covers",
       "default": [],
       "label": "Which curtains",
       "help": "",
       "section": "curtains",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      }
     ]
    },
    {
     "key": "moves",
     "title": "How they move",
     "sub": "a few short moves with pauses, along a curve",
     "inputs": [
      {
       "key": "open_min",
       "kind": "minutes",
       "default": 20,
       "label": "Open over",
       "help": "",
       "section": "moves",
       "optional": false,
       "placeholder": null,
       "pair": "open_curve",
       "least": 1,
       "options": [],
       "per_light": false
      },
      {
       "key": "open_curve",
       "kind": "curve",
       "default": "slow_start",
       "label": "Opening curve",
       "help": "",
       "section": "moves",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "close_min",
       "kind": "minutes",
       "default": 10,
       "label": "Close over",
       "help": "",
       "section": "moves",
       "optional": false,
       "placeholder": null,
       "pair": "close_curve",
       "least": 1,
       "options": [],
       "per_light": false
      },
      {
       "key": "close_curve",
       "kind": "curve",
       "default": "even",
       "label": "Closing curve",
       "help": "",
       "section": "moves",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "every_s",
       "kind": "number",
       "default": 150,
       "label": "A move every",
       "help": "",
       "section": "moves",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": 1,
       "options": [],
       "per_light": false
      },
      {
       "key": "min_step",
       "kind": "number",
       "default": 5,
       "label": "Smallest move",
       "help": "Smaller moves are joined into the next one.",
       "section": "moves",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "tilt_gentle",
       "kind": "on/off",
       "default": true,
       "label": "Gently by tilt too",
       "help": "A tilt asked of the gentle cover goes there gently as well.",
       "section": "moves",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "scale",
       "kind": "choice",
       "default": "open_is_100",
       "label": "Position",
       "help": "",
       "section": "moves",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [
        "open_is_100",
        "closed_is_100"
       ],
       "per_light": false
      }
     ]
    }
   ],
   "inputs": [
    {
     "key": "covers",
     "kind": "covers",
     "default": [],
     "label": "Which curtains",
     "help": "",
     "section": "curtains",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "open_min",
     "kind": "minutes",
     "default": 20,
     "label": "Open over",
     "help": "",
     "section": "moves",
     "optional": false,
     "placeholder": null,
     "pair": "open_curve",
     "least": 1,
     "options": [],
     "per_light": false
    },
    {
     "key": "open_curve",
     "kind": "curve",
     "default": "slow_start",
     "label": "Opening curve",
     "help": "",
     "section": "moves",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "close_min",
     "kind": "minutes",
     "default": 10,
     "label": "Close over",
     "help": "",
     "section": "moves",
     "optional": false,
     "placeholder": null,
     "pair": "close_curve",
     "least": 1,
     "options": [],
     "per_light": false
    },
    {
     "key": "close_curve",
     "kind": "curve",
     "default": "even",
     "label": "Closing curve",
     "help": "",
     "section": "moves",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "every_s",
     "kind": "number",
     "default": 150,
     "label": "A move every",
     "help": "",
     "section": "moves",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": 1,
     "options": [],
     "per_light": false
    },
    {
     "key": "min_step",
     "kind": "number",
     "default": 5,
     "label": "Smallest move",
     "help": "Smaller moves are joined into the next one.",
     "section": "moves",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "tilt_gentle",
     "kind": "on/off",
     "default": true,
     "label": "Gently by tilt too",
     "help": "A tilt asked of the gentle cover goes there gently as well.",
     "section": "moves",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "scale",
     "kind": "choice",
     "default": "open_is_100",
     "label": "Position",
     "help": "",
     "section": "moves",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [
      "open_is_100",
      "closed_is_100"
     ],
     "per_light": false
    }
   ],
   "new_inputs": [],
   "recipe_from": {
    "id": "gentle_curtains",
    "name": "Gentle curtains",
    "library": true
   },
   "chip_inputs": {
    "gentle.move/settings/covers": "covers",
    "gentle.move/settings/open_min": "open_min",
    "gentle.move/settings/open_curve": "open_curve",
    "gentle.move/settings/close_min": "close_min",
    "gentle.move/settings/close_curve": "close_curve",
    "gentle.move/settings/every_s": "every_s",
    "gentle.move/settings/min_step": "min_step",
    "gentle.move/settings/tilt_gentle": "tilt_gentle",
    "gentle.move/settings/scale": "scale"
   },
   "also": {},
   "cycle": null,
   "pw": [],
   "switch_on": null,
   "replaced": "",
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
   "has_trips": false,
   "own_steps": null,
   "row_problems": {},
   "steps": [
    {
     "kw": "WHEN",
     "kw_cls": "kw when",
     "parts": [
      {
       "text": "Living Room Curtains Left, Living Room Curtains Right · gentle",
       "cls": "chip"
      },
      {
       "text": "is asked to open or close",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "gentle.when"
     ],
     "at": ""
    },
    {
     "kw": "BLOCK",
     "kw_cls": "kw blk",
     "parts": [
      {
       "text": "Gentle move",
       "cls": ""
      },
      {
       "text": "— a move every",
       "cls": "w"
      },
      {
       "text": "150 s",
       "cls": "chip num",
       "edit": {
        "id": "gentle.move",
        "path": "settings/every_s",
        "kind": "number",
        "unit": "s",
        "scale": 1
       }
      },
      {
       "text": "· smallest",
       "cls": "w"
      },
      {
       "text": "5 %",
       "cls": "chip num",
       "edit": {
        "id": "gentle.move",
        "path": "settings/min_step",
        "kind": "number",
        "unit": "%",
        "scale": 1,
        "int": true,
        "min": 1,
        "max": 100
       }
      }
     ],
     "note": "Plans the moves along the curve and remembers where it is, through a restart.",
     "ind": false,
     "ids": [
      "gentle.move"
     ],
     "at": ""
    },
    {
     "kw": "open",
     "kw_cls": "kw br",
     "parts": [
      {
       "text": "then",
       "cls": "w"
      },
      {
       "text": "Living Room Curtains Left, Living Room Curtains Right",
       "cls": "chip"
      },
      {
       "text": "open gently over",
       "cls": "w"
      },
      {
       "text": "20 min",
       "cls": "chip num",
       "edit": {
        "id": "gentle.move",
        "path": "settings/open_min",
        "kind": "number",
        "unit": "min",
        "scale": 1,
        "int": false,
        "min": 0,
        "max": null
       }
      },
      {
       "text": "·",
       "cls": "w"
      },
      {
       "text": "slow start",
       "cls": "chip"
      }
     ],
     "note": "",
     "ind": true,
     "ids": [
      "gentle.open"
     ],
     "at": "gentle.move/open"
    },
    {
     "kw": "close",
     "kw_cls": "kw br",
     "parts": [
      {
       "text": "then",
       "cls": "w"
      },
      {
       "text": "Living Room Curtains Left, Living Room Curtains Right",
       "cls": "chip"
      },
      {
       "text": "close gently over",
       "cls": "w"
      },
      {
       "text": "10 min",
       "cls": "chip num",
       "edit": {
        "id": "gentle.move",
        "path": "settings/close_min",
        "kind": "number",
        "unit": "min",
        "scale": 1,
        "int": false,
        "min": 0,
        "max": null
       }
      },
      {
       "text": "·",
       "cls": "w"
      },
      {
       "text": "even",
       "cls": "chip"
      }
     ],
     "note": "",
     "ind": true,
     "ids": [
      "gentle.close"
     ],
     "at": "gentle.move/close"
    }
   ],
   "rows": [
    {
     "id": "gentle.when",
     "kind": "when",
     "triggers": [
      {
       "kind": "cover_asked"
      }
     ]
    },
    {
     "id": "gentle.move",
     "kind": "block",
     "block": "gentle_move",
     "settings": {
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
     "branches": {
      "open": [
       {
        "id": "gentle.open",
        "kind": "then"
       }
      ],
      "close": [
       {
        "id": "gentle.close",
        "kind": "then"
       }
      ]
     }
    }
   ],
   "recipe_note": "Made from the Gentle curtains recipe. Change a step and this becomes your own copy; the recipe and other automations made from it don’t change.",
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
   "made_for_ha": [],
   "house_brightness": {
    "day": 70,
    "evening": 30,
    "night": 10
   },
   "house_from": []
  },
  "pantry_light": {
   "sections": [
    {
     "key": "sensors",
     "title": "Sensors",
     "sub": "",
     "inputs": [
      {
       "key": "sensors",
       "kind": "sensors",
       "default": [],
       "label": "Sees someone",
       "help": "",
       "section": "sensors",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "distance_sensors",
       "kind": "sensors",
       "default": [],
       "label": "Distance",
       "help": "",
       "section": "sensors",
       "optional": true,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "max_distance_m",
       "kind": "metres",
       "default": null,
       "label": "Counts within",
       "help": "Empty or 0 m: any distance.",
       "section": "sensors",
       "optional": true,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      }
     ]
    },
    {
     "key": "lights",
     "title": "Lights",
     "sub": "by time of day",
     "inputs": [
      {
       "key": "lights",
       "kind": "lights by time of day",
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
       "label": "Lights",
       "help": "",
       "section": "lights",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "brightness",
       "kind": "brightness by time of day",
       "default": "house.brightness",
       "label": "Brightness",
       "help": "How bright a dimmable light comes on when this automation turns it on.",
       "section": "lights",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      }
     ]
    },
    {
     "key": "ranges",
     "title": "Distance ranges",
     "sub": "other lights by how far away someone is",
     "inputs": [
      {
       "key": "ranges",
       "kind": "distance ranges",
       "default": [],
       "label": "Ranges",
       "help": "None: the lights above, at any distance within the limit.",
       "section": "ranges",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      }
     ]
    },
    {
     "key": "seen",
     "title": "When someone is seen",
     "sub": "",
     "inputs": [
      {
       "key": "on_after_s",
       "kind": "seconds",
       "default": "house.on_after_s",
       "label": "Turn on after they’ve been seen for",
       "help": "",
       "section": "seen",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "off_after_s",
       "kind": "seconds",
       "default": "house.off_after_s",
       "label": "Turn off when nobody is seen for",
       "help": "",
       "section": "seen",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      }
     ]
    },
    {
     "key": "by_hand",
     "title": "A light turned off by hand",
     "sub": "",
     "inputs": [
      {
       "key": "pause_lights",
       "kind": "lights",
       "default": null,
       "label": "Lights that count",
       "help": "Empty: its own lights.",
       "section": "by_hand",
       "optional": true,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      }
     ]
    },
    {
     "key": "silent",
     "title": "A sensor that stops talking",
     "sub": "",
     "inputs": []
    }
   ],
   "inputs": [
    {
     "key": "sensors",
     "kind": "sensors",
     "default": [],
     "label": "Sees someone",
     "help": "",
     "section": "sensors",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "lights",
     "kind": "lights by time of day",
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
     "label": "Lights",
     "help": "",
     "section": "lights",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "distance_sensors",
     "kind": "sensors",
     "default": [],
     "label": "Distance",
     "help": "",
     "section": "sensors",
     "optional": true,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "max_distance_m",
     "kind": "metres",
     "default": null,
     "label": "Counts within",
     "help": "Empty or 0 m: any distance.",
     "section": "sensors",
     "optional": true,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "ranges",
     "kind": "distance ranges",
     "default": [],
     "label": "Ranges",
     "help": "None: the lights above, at any distance within the limit.",
     "section": "ranges",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "pause_lights",
     "kind": "lights",
     "default": null,
     "label": "Lights that count",
     "help": "Empty: its own lights.",
     "section": "by_hand",
     "optional": true,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "on_after_s",
     "kind": "seconds",
     "default": "house.on_after_s",
     "label": "Turn on after they’ve been seen for",
     "help": "",
     "section": "seen",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "off_after_s",
     "kind": "seconds",
     "default": "house.off_after_s",
     "label": "Turn off when nobody is seen for",
     "help": "",
     "section": "seen",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "brightness",
     "kind": "brightness by time of day",
     "default": "house.brightness",
     "label": "Brightness",
     "help": "How bright a dimmable light comes on when this automation turns it on.",
     "section": "lights",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    }
   ],
   "new_inputs": [],
   "recipe_from": {
    "id": "motion_light",
    "name": "Motion light",
    "library": true
   },
   "chip_inputs": {
    "motion.when/triggers/0/entity": "sensors",
    "motion.when/triggers/1/entity": "distance_sensors",
    "motion.presence/settings/sensors": "sensors",
    "motion.presence/settings/lights": "lights",
    "motion.presence/settings/distance_sensors": "distance_sensors",
    "motion.presence/settings/max_distance_m": "max_distance_m",
    "motion.presence/settings/ranges": "ranges",
    "motion.presence/settings/pause_lights": "pause_lights",
    "motion.presence/settings/on_after_s": "on_after_s",
    "motion.presence/settings/off_after_s": "off_after_s",
    "motion.presence/settings/brightness": "brightness"
   },
   "also": {},
   "cycle": null,
   "pw": [],
   "switch_on": null,
   "replaced": "",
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
   "has_trips": false,
   "own_steps": null,
   "row_problems": {},
   "steps": [
    {
     "kw": "WHEN",
     "kw_cls": "kw when",
     "parts": [
      {
       "text": "Pantry Motion Sensor",
       "cls": "chip sn",
       "edit": {
        "id": "motion.when",
        "path": "triggers/0/entity",
        "kind": "entity",
        "role": "sensor"
       }
      },
      {
       "text": "turns on",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "motion.when"
     ],
     "at": ""
    },
    {
     "kw": "BLOCK",
     "kw_cls": "kw blk",
     "parts": [
      {
       "text": "Presence light",
       "cls": ""
      },
      {
       "text": "—",
       "cls": "w"
      },
      {
       "text": "Pantry Light",
       "cls": "chip lt",
       "edit": {
        "id": "motion.presence",
        "path": "settings/lights",
        "kind": "period_lights"
       }
      },
      {
       "text": "by time of day, off when nobody is seen by",
       "cls": "w"
      },
      {
       "text": "Pantry Motion Sensor",
       "cls": "chip sn",
       "edit": {
        "id": "motion.presence",
        "path": "settings/sensors",
        "kind": "entities",
        "role": "presence"
       }
      }
     ],
     "note": "A light turned off by hand stays off until the room is empty.",
     "ind": false,
     "ids": [
      "motion.presence"
     ],
     "at": ""
    }
   ],
   "rows": [
    {
     "id": "motion.when",
     "kind": "when",
     "triggers": [
      {
       "kind": "state",
       "entity": "binary_sensor.pantry",
       "to": "on"
      }
     ]
    },
    {
     "id": "motion.presence",
     "kind": "block",
     "block": "presence_light",
     "settings": {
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
      "off_after_s": 20
     }
    }
   ],
   "recipe_note": "Made from the Motion light recipe. Change a step and this becomes your own copy; the recipe and other automations made from it don’t change.",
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
   "made_for_ha": [],
   "house_brightness": {
    "day": 70,
    "evening": 30,
    "night": 10
   },
   "house_from": [
    "on_after_s",
    "brightness"
   ]
  },
  "silent_battery_sensors": {
   "sections": [
    {
     "key": "sensors",
     "title": "Sensors",
     "sub": "",
     "inputs": [
      {
       "key": "entities",
       "kind": "sensors",
       "default": [],
       "label": "Sensors",
       "help": "",
       "section": "sensors",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "when",
       "kind": "choice",
       "default": "unavailable",
       "label": "Counts when it is",
       "help": "",
       "section": "sensors",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [
        "unavailable",
        "silent"
       ],
       "per_light": false
      },
      {
       "key": "for_min",
       "kind": "minutes",
       "default": 120,
       "label": "For",
       "help": "",
       "section": "sensors",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": 1,
       "options": [],
       "per_light": false
      }
     ]
    },
    {
     "key": "tell",
     "title": "Tell",
     "sub": "",
     "inputs": [
      {
       "key": "title",
       "kind": "text",
       "default": "Zigbee sensor stopped reporting",
       "label": "Title",
       "help": "",
       "section": "tell",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "message",
       "kind": "text",
       "default": "{name} has been silent since {since}. Press the button on the device.",
       "label": "Message",
       "help": "{name} and {since} are filled in.",
       "section": "tell",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "phone_message",
       "kind": "text",
       "default": "Check the disconnected sensors",
       "label": "On a phone",
       "help": "",
       "section": "tell",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "notify_targets",
       "kind": "notify targets",
       "default": [
        "persistent"
       ],
       "label": "Tell",
       "help": "",
       "section": "tell",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      }
     ]
    },
    {
     "key": "made",
     "title": "Made for Home Assistant",
     "sub": "other automations and dashboards can use it",
     "inputs": [
      {
       "key": "sensors_silent",
       "kind": "on/off",
       "default": false,
       "label": "A sensor for “sensors silent”",
       "help": "binary_sensor.sensors_silent: on while any of them is silent, which ones and since when.",
       "section": "made",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      }
     ]
    }
   ],
   "inputs": [
    {
     "key": "entities",
     "kind": "sensors",
     "default": [],
     "label": "Sensors",
     "help": "",
     "section": "sensors",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "when",
     "kind": "choice",
     "default": "unavailable",
     "label": "Counts when it is",
     "help": "",
     "section": "sensors",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [
      "unavailable",
      "silent"
     ],
     "per_light": false
    },
    {
     "key": "for_min",
     "kind": "minutes",
     "default": 120,
     "label": "For",
     "help": "",
     "section": "sensors",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": 1,
     "options": [],
     "per_light": false
    },
    {
     "key": "title",
     "kind": "text",
     "default": "Zigbee sensor stopped reporting",
     "label": "Title",
     "help": "",
     "section": "tell",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "message",
     "kind": "text",
     "default": "{name} has been silent since {since}. Press the button on the device.",
     "label": "Message",
     "help": "{name} and {since} are filled in.",
     "section": "tell",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "phone_message",
     "kind": "text",
     "default": "Check the disconnected sensors",
     "label": "On a phone",
     "help": "",
     "section": "tell",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "notify_targets",
     "kind": "notify targets",
     "default": [
      "persistent"
     ],
     "label": "Tell",
     "help": "",
     "section": "tell",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "sensors_silent",
     "kind": "on/off",
     "default": false,
     "label": "A sensor for “sensors silent”",
     "help": "binary_sensor.sensors_silent: on while any of them is silent, which ones and since when.",
     "section": "made",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    }
   ],
   "new_inputs": [],
   "recipe_from": {
    "id": "watchdog",
    "name": "Sensor watchdog",
    "library": true
   },
   "chip_inputs": {
    "watchdog.when/triggers/0/entity": "entities",
    "watchdog.when/triggers/0/to": "when",
    "watchdog.block/settings/entities": "entities",
    "watchdog.block/settings/when": "when",
    "watchdog.block/settings/for_min": "for_min",
    "watchdog.block/settings/title": "title",
    "watchdog.block/settings/message": "message",
    "watchdog.block/settings/phone_message": "phone_message",
    "watchdog.block/settings/notify_targets": "notify_targets"
   },
   "also": {},
   "cycle": null,
   "pw": [],
   "switch_on": null,
   "replaced": "",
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
   "has_trips": false,
   "own_steps": null,
   "row_problems": {},
   "steps": [
    {
     "kw": "WHEN",
     "kw_cls": "kw when",
     "parts": [
      {
       "text": "Room 1 Temp Sensor",
       "cls": "chip sn",
       "edit": {
        "id": "watchdog.when",
        "path": "triggers/0/entity",
        "kind": "entity",
        "role": "sensor"
       }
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
       "cls": "chip sn",
       "edit": {
        "id": "watchdog.when",
        "path": "triggers/1/entity",
        "kind": "entity",
        "role": "sensor"
       }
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
       "cls": "chip sn",
       "edit": {
        "id": "watchdog.when",
        "path": "triggers/2/entity",
        "kind": "entity",
        "role": "sensor"
       }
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
       "cls": "chip sn",
       "edit": {
        "id": "watchdog.when",
        "path": "triggers/3/entity",
        "kind": "entity",
        "role": "sensor"
       }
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
       "cls": "chip sn",
       "edit": {
        "id": "watchdog.when",
        "path": "triggers/4/entity",
        "kind": "entity",
        "role": "sensor"
       }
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
       "cls": "chip sn",
       "edit": {
        "id": "watchdog.when",
        "path": "triggers/5/entity",
        "kind": "entity",
        "role": "sensor"
       }
      },
      {
       "text": "changes",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "watchdog.when"
     ],
     "at": ""
    },
    {
     "kw": "BLOCK",
     "kw_cls": "kw blk",
     "parts": [
      {
       "text": "Sensor watchdog",
       "cls": ""
      },
      {
       "text": "—",
       "cls": "w"
      },
      {
       "text": "Room 1 Temp Sensor",
       "cls": "chip sn",
       "edit": {
        "id": "watchdog.block",
        "path": "settings/entities",
        "kind": "entities",
        "role": "sensor"
       }
      },
      {
       "text": "Room 2 Temp Sensor",
       "cls": "chip sn",
       "edit": {
        "id": "watchdog.block",
        "path": "settings/entities",
        "kind": "entities",
        "role": "sensor"
       }
      },
      {
       "text": "Room 3 Temp Sensor",
       "cls": "chip sn",
       "edit": {
        "id": "watchdog.block",
        "path": "settings/entities",
        "kind": "entities",
        "role": "sensor"
       }
      },
      {
       "text": "Room 4 Temp Sensor",
       "cls": "chip sn",
       "edit": {
        "id": "watchdog.block",
        "path": "settings/entities",
        "kind": "entities",
        "role": "sensor"
       }
      },
      {
       "text": "Room 5 Temp Sensor",
       "cls": "chip sn",
       "edit": {
        "id": "watchdog.block",
        "path": "settings/entities",
        "kind": "entities",
        "role": "sensor"
       }
      },
      {
       "text": "Bathroom Temp Sensor",
       "cls": "chip sn",
       "edit": {
        "id": "watchdog.block",
        "path": "settings/entities",
        "kind": "entities",
        "role": "sensor"
       }
      },
      {
       "text": "silent or unavailable for",
       "cls": "w"
      },
      {
       "text": "2 h",
       "cls": "chip num",
       "edit": {
        "id": "watchdog.block",
        "path": "settings/for_min",
        "kind": "number",
        "unit": "h",
        "scale": 60,
        "int": true,
        "min": 0,
        "max": null
       }
      },
      {
       "text": "→ tell",
       "cls": "w"
      },
      {
       "text": "Phone",
       "cls": "chip",
       "edit": {
        "id": "watchdog.block",
        "path": "settings/notify_targets",
        "kind": "entities",
        "role": "notify"
       }
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "watchdog.block"
     ],
     "at": ""
    },
    {
     "kw": "MAKES",
     "kw_cls": "kw mk",
     "parts": [
      {
       "text": "binary_sensor.sensors_silent",
       "cls": "chip fn"
      },
      {
       "text": "its state and attributes, for Home Assistant",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "makes.silent"
     ],
     "at": ""
    }
   ],
   "rows": [
    {
     "id": "watchdog.when",
     "kind": "when",
     "triggers": [
      {
       "kind": "state",
       "entity": "sensor.room_1_temperature"
      },
      {
       "kind": "state",
       "entity": "sensor.room_2_temperature"
      },
      {
       "kind": "state",
       "entity": "sensor.room_3_temperature"
      },
      {
       "kind": "state",
       "entity": "sensor.room_4_temperature"
      },
      {
       "kind": "state",
       "entity": "sensor.room_5_temperature"
      },
      {
       "kind": "state",
       "entity": "sensor.bath_humidity"
      }
     ]
    },
    {
     "id": "watchdog.block",
     "kind": "block",
     "block": "watchdog",
     "settings": {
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
     }
    },
    {
     "id": "makes.silent",
     "kind": "makes",
     "settings": {
      "key": "silent",
      "block": "watchdog.block",
      "value": "silent",
      "domain": "binary_sensor",
      "name": "Sensors silent",
      "id": "binary_sensor.sensors_silent",
      "optional": true,
      "enabled": false
     }
    }
   ],
   "recipe_note": "Made from the Sensor watchdog recipe. Change a step and this becomes your own copy; the recipe and other automations made from it don’t change.",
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
    ],
    "sensors_silent": false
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
    },
    {
     "key": "sensors_silent",
     "kind": "bool",
     "default": false,
     "house_key": null
    }
   ],
   "made_for_ha": [],
   "house_brightness": {
    "day": 70,
    "evening": 30,
    "night": 10
   },
   "house_from": []
  },
  "washing_machine": {
   "sections": [
    {
     "key": "plug",
     "title": "The plug",
     "sub": "what Roomwise reads",
     "inputs": [
      {
       "key": "power",
       "kind": "sensor",
       "default": null,
       "label": "Power",
       "help": "",
       "section": "plug",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "energy",
       "kind": "sensor",
       "default": null,
       "label": "Energy counter",
       "help": "For kWh and cost per cycle.",
       "section": "plug",
       "optional": true,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "price",
       "kind": "sensor",
       "default": null,
       "label": "Price",
       "help": "Empty: from Settings › Electricity tariff. The price when each kWh was used counts.",
       "section": "plug",
       "optional": true,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "cycle_sensor",
       "kind": "sensor",
       "default": null,
       "label": "Its Appliance Cycle sensor",
       "help": "Read instead of the plug until switching on takes it over: idle, running, finished.",
       "section": "plug",
       "optional": true,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "own_cycle",
       "kind": "on/off",
       "default": true,
       "label": "Detects its own cycle",
       "help": "Off: it reads its Appliance Cycle sensor.",
       "section": "plug",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      }
     ]
    },
    {
     "key": "cycle",
     "title": "The cycle",
     "sub": "when it counts as running and finished",
     "inputs": [
      {
       "key": "start_w",
       "kind": "watts",
       "default": 10,
       "label": "Running above · for",
       "help": "Standby on most plugs is a few watts.",
       "section": "cycle",
       "optional": false,
       "placeholder": null,
       "pair": "start_min",
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "start_min",
       "kind": "minutes",
       "default": 2,
       "label": "",
       "help": "",
       "section": "cycle",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "idle_w",
       "kind": "watts",
       "default": 5,
       "label": "Finished below · for",
       "help": "Long enough that a pause mid-wash doesn’t count (washers pause 6–7 min).",
       "section": "cycle",
       "optional": false,
       "placeholder": null,
       "pair": "finish_min",
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "finish_min",
       "kind": "minutes",
       "default": 10,
       "label": "",
       "help": "",
       "section": "cycle",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "finished_min",
       "kind": "minutes",
       "default": 60,
       "label": "Shows “finished” for",
       "help": "Then back to idle.",
       "section": "cycle",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "lockout_min",
       "kind": "minutes",
       "default": 5,
       "label": "Ignore a restart within",
       "help": "Opening the door after finishing doesn’t start a new cycle.",
       "section": "cycle",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      }
     ]
    },
    {
     "key": "tell",
     "title": "Notices",
     "sub": "",
     "inputs": [
      {
       "key": "appliance_name",
       "kind": "text",
       "default": "",
       "label": "Its name in the message",
       "help": "",
       "section": "tell",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "emoji",
       "kind": "text",
       "default": "🧺",
       "label": "Emoji",
       "help": "",
       "section": "tell",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "currency",
       "kind": "text",
       "default": "UAH",
       "label": "Currency",
       "help": "",
       "section": "tell",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "notify_targets",
       "kind": "notify targets",
       "default": [],
       "label": "Send to",
       "help": "",
       "section": "tell",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "notify_start",
       "kind": "on/off",
       "default": true,
       "label": "When it starts",
       "help": "",
       "section": "tell",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "notify_finish",
       "kind": "on/off",
       "default": true,
       "label": "When it finishes",
       "help": "How long it ran, energy and cost.",
       "section": "tell",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      }
     ]
    },
    {
     "key": "made",
     "title": "Made for Home Assistant",
     "sub": "other automations and dashboards can use it",
     "inputs": [
      {
       "key": "monthly",
       "kind": "on/off",
       "default": false,
       "label": "Monthly energy, by tariff zone",
       "help": "Zones from Settings › Electricity tariff · replaces the hand-made utility meter.",
       "section": "made",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      }
     ]
    }
   ],
   "inputs": [
    {
     "key": "power",
     "kind": "sensor",
     "default": null,
     "label": "Power",
     "help": "",
     "section": "plug",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "energy",
     "kind": "sensor",
     "default": null,
     "label": "Energy counter",
     "help": "For kWh and cost per cycle.",
     "section": "plug",
     "optional": true,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "price",
     "kind": "sensor",
     "default": null,
     "label": "Price",
     "help": "Empty: from Settings › Electricity tariff. The price when each kWh was used counts.",
     "section": "plug",
     "optional": true,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "cycle_sensor",
     "kind": "sensor",
     "default": null,
     "label": "Its Appliance Cycle sensor",
     "help": "Read instead of the plug until switching on takes it over: idle, running, finished.",
     "section": "plug",
     "optional": true,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "own_cycle",
     "kind": "on/off",
     "default": true,
     "label": "Detects its own cycle",
     "help": "Off: it reads its Appliance Cycle sensor.",
     "section": "plug",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "start_w",
     "kind": "watts",
     "default": 10,
     "label": "Running above · for",
     "help": "Standby on most plugs is a few watts.",
     "section": "cycle",
     "optional": false,
     "placeholder": null,
     "pair": "start_min",
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "start_min",
     "kind": "minutes",
     "default": 2,
     "label": "",
     "help": "",
     "section": "cycle",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "idle_w",
     "kind": "watts",
     "default": 5,
     "label": "Finished below · for",
     "help": "Long enough that a pause mid-wash doesn’t count (washers pause 6–7 min).",
     "section": "cycle",
     "optional": false,
     "placeholder": null,
     "pair": "finish_min",
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "finish_min",
     "kind": "minutes",
     "default": 10,
     "label": "",
     "help": "",
     "section": "cycle",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "finished_min",
     "kind": "minutes",
     "default": 60,
     "label": "Shows “finished” for",
     "help": "Then back to idle.",
     "section": "cycle",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "lockout_min",
     "kind": "minutes",
     "default": 5,
     "label": "Ignore a restart within",
     "help": "Opening the door after finishing doesn’t start a new cycle.",
     "section": "cycle",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "appliance_name",
     "kind": "text",
     "default": "",
     "label": "Its name in the message",
     "help": "",
     "section": "tell",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "emoji",
     "kind": "text",
     "default": "🧺",
     "label": "Emoji",
     "help": "",
     "section": "tell",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "currency",
     "kind": "text",
     "default": "UAH",
     "label": "Currency",
     "help": "",
     "section": "tell",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "notify_targets",
     "kind": "notify targets",
     "default": [],
     "label": "Send to",
     "help": "",
     "section": "tell",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "notify_start",
     "kind": "on/off",
     "default": true,
     "label": "When it starts",
     "help": "",
     "section": "tell",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "notify_finish",
     "kind": "on/off",
     "default": true,
     "label": "When it finishes",
     "help": "How long it ran, energy and cost.",
     "section": "tell",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "monthly",
     "kind": "on/off",
     "default": false,
     "label": "Monthly energy, by tariff zone",
     "help": "Zones from Settings › Electricity tariff · replaces the hand-made utility meter.",
     "section": "made",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    }
   ],
   "new_inputs": [],
   "recipe_from": {
    "id": "appliance",
    "name": "Appliance finished",
    "library": true
   },
   "chip_inputs": {
    "appliance.cycle/settings/sensor": "cycle_sensor",
    "appliance.cycle/settings/power": "power",
    "appliance.cycle/settings/energy": "energy",
    "appliance.cycle/settings/price": "price",
    "appliance.cycle/settings/own_cycle": "own_cycle",
    "appliance.cycle/settings/start_w": "start_w",
    "appliance.cycle/settings/start_min": "start_min",
    "appliance.cycle/settings/idle_w": "idle_w",
    "appliance.cycle/settings/finish_min": "finish_min",
    "appliance.cycle/settings/finished_min": "finished_min",
    "appliance.cycle/settings/lockout_min": "lockout_min",
    "appliance.cycle/settings/monthly": "monthly",
    "appliance.cycle/settings/name": "appliance_name",
    "appliance.cycle/settings/emoji": "emoji",
    "appliance.cycle/settings/currency": "currency",
    "appliance.started/action/targets": "notify_targets",
    "appliance.finished/action/targets": "notify_targets"
   },
   "also": {},
   "cycle": {
    "state": "running",
    "points": "0.0,97.8 3.8,15.9 20.0,14.7 22.5,84.7 27.5,90.5 32.5,81.8 37.5,91.4 42.5,83.5 47.5,89.3 52.5,82.2 57.5,91.0 62.5,81.4 67.5,88.5 72.5,83.1 77.5,90.1 82.5,85.1 85.0,20.9 95.0,21.7",
    "idle_y": 97.8,
    "start": "00:30 start",
    "now": "now 01:10",
    "idle": "dashed: 5 W idle line",
    "aria": "Power over the cycle so far: between 4 and 2,010 W, now 1,840 W"
   },
   "pw": [
    {
     "k": "Energy so far",
     "v": "0.42 kWh"
    },
    {
     "k": "Cost so far",
     "v": "1.81 UAH"
    },
    {
     "k": "Last cycle",
     "v": "1 h 42 min"
    }
   ],
   "switch_on": {
    "question": "Switch on Washing machine? This turns off the Appliance Cycle entry “Washing machine” and Roomwise takes over sensor.washing_machine_cycle. Same entity id, so its history, dashboards and other automations carry on. The cycle running now is picked up where it is.",
    "foot": "Replaces the Appliance Cycle entry “Washing machine” and the old automation “Washing machine notify”"
   },
   "replaced": "",
   "id": "washing_machine",
   "name": "Washing machine",
   "room": "House",
   "on": true,
   "area_id": null,
   "recipe_id": "appliance",
   "old": "Appliance Cycle · Washing machine",
   "overrides": {},
   "names": {
    "sensor.washer_plug_power": "Washing Machine Plug Power",
    "sensor.washer_plug_energy": "Washing Machine Plug Energy",
    "notify.phone": "Phone"
   },
   "does": [
    {
     "text": "Washing machine",
     "cls": "chip sn"
    },
    {
     "text": "starts and finishes → tell",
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
   "hero": "Running · 38 min",
   "hero_sub": "started 00:32 · drawing 1,840 W",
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
   "has_trips": false,
   "own_steps": null,
   "row_problems": {},
   "steps": [
    {
     "kw": "BLOCK",
     "kw_cls": "kw blk",
     "parts": [
      {
       "text": "Appliance finished",
       "cls": ""
      },
      {
       "text": "—",
       "cls": "w"
      },
      {
       "text": "a cycle sensor",
       "cls": "chip ph",
       "edit": {
        "id": "appliance.cycle",
        "path": "settings/sensor",
        "kind": "entity",
        "role": "sensor"
       }
      },
      {
       "text": "starts and finishes → tell",
       "cls": "w"
      },
      {
       "text": "someone",
       "cls": "chip ph",
       "edit": {
        "id": "appliance.cycle",
        "path": "settings/targets",
        "kind": "entities",
        "role": "notify"
       }
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "appliance.cycle"
     ],
     "at": ""
    },
    {
     "kw": "started",
     "kw_cls": "kw br",
     "parts": [
      {
       "text": "then",
       "cls": "w"
      },
      {
       "text": "tell",
       "cls": "w"
      },
      {
       "text": "Phone",
       "cls": "chip",
       "edit": {
        "id": "appliance.started",
        "path": "action/targets",
        "kind": "entities",
        "role": "notify"
       }
      }
     ],
     "note": "",
     "ind": true,
     "ids": [
      "appliance.started"
     ],
     "at": "appliance.cycle/started"
    },
    {
     "kw": "finished",
     "kw_cls": "kw br",
     "parts": [
      {
       "text": "then",
       "cls": "w"
      },
      {
       "text": "tell",
       "cls": "w"
      },
      {
       "text": "Phone",
       "cls": "chip",
       "edit": {
        "id": "appliance.finished",
        "path": "action/targets",
        "kind": "entities",
        "role": "notify"
       }
      }
     ],
     "note": "",
     "ind": true,
     "ids": [
      "appliance.finished"
     ],
     "at": "appliance.cycle/finished"
    },
    {
     "kw": "MAKES",
     "kw_cls": "kw mk",
     "parts": [
      {
       "text": "sensor.washing_machine_cycle",
       "cls": "chip fn"
      },
      {
       "text": "its state and attributes, for Home Assistant",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "makes.cycle"
     ],
     "at": ""
    },
    {
     "kw": "MAKES",
     "kw_cls": "kw mk",
     "parts": [
      {
       "text": "sensor.washing_machine_monthly_{zone|slug}",
       "cls": "chip fn"
      },
      {
       "text": "its state and attributes, for Home Assistant",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "makes.monthly"
     ],
     "at": ""
    }
   ],
   "rows": [
    {
     "id": "appliance.cycle",
     "kind": "block",
     "block": "appliance_cycle",
     "settings": {
      "sensor": null,
      "power": "sensor.washer_plug_power",
      "energy": "sensor.washer_plug_energy",
      "price": null,
      "own_cycle": true,
      "start_w": 10,
      "start_min": 2,
      "idle_w": 5,
      "finish_min": 10,
      "finished_min": 60,
      "lockout_min": 5,
      "monthly": true,
      "name": "Washing machine",
      "emoji": "🧺",
      "currency": "UAH"
     },
     "branches": {
      "started": [
       {
        "id": "appliance.started",
        "kind": "then",
        "action": {
         "kind": "notify",
         "targets": [
          "notify.phone"
         ],
         "params": {
          "title": "{title}",
          "message": "{message}"
         }
        }
       }
      ],
      "finished": [
       {
        "id": "appliance.finished",
        "kind": "then",
        "action": {
         "kind": "notify",
         "targets": [
          "notify.phone"
         ],
         "params": {
          "title": "{title}",
          "message": "{message}"
         }
        }
       }
      ]
     }
    },
    {
     "id": "makes.cycle",
     "kind": "makes",
     "settings": {
      "key": "cycle",
      "block": "appliance.cycle",
      "value": "cycle",
      "domain": "sensor",
      "name": "Washing machine cycle",
      "id": "sensor.washing_machine_cycle",
      "optional": true,
      "enabled": true,
      "options": [
       "idle",
       "running",
       "paused",
       "finished"
      ]
     }
    },
    {
     "id": "makes.monthly",
     "kind": "makes",
     "settings": {
      "key": "monthly",
      "block": "appliance.cycle",
      "value": "monthly",
      "domain": "sensor",
      "name": "Washing machine monthly {zone|lower}",
      "id": "sensor.washing_machine_monthly_{zone|slug}",
      "optional": true,
      "enabled": true,
      "each": "zone",
      "device_class": "energy",
      "unit": "kWh",
      "state_class": "total"
     }
    }
   ],
   "recipe_note": "Made from the Appliance finished recipe. Change a step and this becomes your own copy; the recipe and other automations made from it don’t change.",
   "form": {
    "power": "sensor.washer_plug_power",
    "energy": "sensor.washer_plug_energy",
    "price": null,
    "cycle_sensor": null,
    "own_cycle": true,
    "start_w": 10,
    "start_min": 2,
    "idle_w": 5,
    "finish_min": 10,
    "finished_min": 60,
    "lockout_min": 5,
    "appliance_name": "Washing machine",
    "emoji": "🧺",
    "currency": "UAH",
    "notify_targets": [
     "notify.phone"
    ],
    "notify_start": true,
    "notify_finish": true,
    "monthly": true
   },
   "fields": [
    {
     "key": "power",
     "kind": "entity",
     "default": null,
     "house_key": null
    },
    {
     "key": "energy",
     "kind": "entity",
     "default": null,
     "house_key": null
    },
    {
     "key": "price",
     "kind": "entity",
     "default": null,
     "house_key": null
    },
    {
     "key": "cycle_sensor",
     "kind": "entity",
     "default": null,
     "house_key": null
    },
    {
     "key": "own_cycle",
     "kind": "bool",
     "default": true,
     "house_key": null
    },
    {
     "key": "start_w",
     "kind": "number",
     "default": 10,
     "house_key": null
    },
    {
     "key": "start_min",
     "kind": "number",
     "default": 2,
     "house_key": null
    },
    {
     "key": "idle_w",
     "kind": "number",
     "default": 5,
     "house_key": null
    },
    {
     "key": "finish_min",
     "kind": "number",
     "default": 10,
     "house_key": null
    },
    {
     "key": "finished_min",
     "kind": "number",
     "default": 60,
     "house_key": null
    },
    {
     "key": "lockout_min",
     "kind": "number",
     "default": 5,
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
    },
    {
     "key": "monthly",
     "kind": "bool",
     "default": false,
     "house_key": null
    }
   ],
   "made_for_ha": [
    {
     "key": "cycle",
     "name": "Washing machine cycle",
     "id": "sensor.washing_machine_cycle",
     "state": "running",
     "sub": "sensor",
     "optional": true,
     "enabled": true,
     "kinds": "idle · running · finished, with started, finished, energy and cost",
     "unit": null
    },
    {
     "key": "monthly_day",
     "name": "Washing machine monthly day",
     "id": "sensor.washing_machine_monthly_day",
     "state": "14.2",
     "sub": "sensor",
     "optional": true,
     "enabled": true,
     "kinds": "sensor",
     "unit": "kWh"
    },
    {
     "key": "monthly_night",
     "name": "Washing machine monthly night",
     "id": "sensor.washing_machine_monthly_night",
     "state": "6.8",
     "sub": "sensor",
     "optional": true,
     "enabled": true,
     "kinds": "sensor",
     "unit": "kWh"
    }
   ],
   "house_brightness": {
    "day": 70,
    "evening": 30,
    "night": 10
   },
   "house_from": []
  },
  "tariff_sync": {
   "sections": [
    {
     "key": "tariff",
     "title": "Tariff",
     "sub": "",
     "inputs": [
      {
       "key": "source",
       "kind": "sensor",
       "default": null,
       "label": "Tariff from",
       "help": "",
       "section": "tariff",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "selects",
       "kind": "entities",
       "default": [],
       "label": "Selects to set",
       "help": "",
       "section": "tariff",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "on_option",
       "kind": "text",
       "default": "night",
       "label": "While it’s on",
       "help": "",
       "section": "tariff",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "off_option",
       "kind": "text",
       "default": "day",
       "label": "While it’s off",
       "help": "",
       "section": "tariff",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      },
      {
       "key": "at_start",
       "kind": "on/off",
       "default": true,
       "label": "Set them when Home Assistant starts",
       "help": "",
       "section": "tariff",
       "optional": false,
       "placeholder": null,
       "pair": null,
       "least": null,
       "options": [],
       "per_light": false
      }
     ]
    }
   ],
   "inputs": [
    {
     "key": "source",
     "kind": "sensor",
     "default": null,
     "label": "Tariff from",
     "help": "",
     "section": "tariff",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "selects",
     "kind": "entities",
     "default": [],
     "label": "Selects to set",
     "help": "",
     "section": "tariff",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "on_option",
     "kind": "text",
     "default": "night",
     "label": "While it’s on",
     "help": "",
     "section": "tariff",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "off_option",
     "kind": "text",
     "default": "day",
     "label": "While it’s off",
     "help": "",
     "section": "tariff",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "at_start",
     "kind": "on/off",
     "default": true,
     "label": "Set them when Home Assistant starts",
     "help": "",
     "section": "tariff",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    }
   ],
   "new_inputs": [],
   "recipe_from": {
    "id": "tariff",
    "name": "Tariff sync",
    "library": true
   },
   "chip_inputs": {
    "tariff.on.when/triggers/0/entity": "source",
    "tariff.on.if/condition/entity": "source",
    "tariff.on.set/action/targets": "selects",
    "tariff.on.set/action/params/option": "on_option",
    "tariff.off.when/triggers/0/entity": "source",
    "tariff.off.if/condition/entity": "source",
    "tariff.off.set/action/targets": "selects",
    "tariff.off.set/action/params/option": "off_option"
   },
   "also": {},
   "cycle": null,
   "pw": [],
   "switch_on": null,
   "replaced": "Replaced by Electricity tariff — delete it when you like",
   "id": "tariff_sync",
   "name": "Tariff sync",
   "room": "House",
   "on": false,
   "area_id": null,
   "recipe_id": "tariff",
   "old": "",
   "overrides": {},
   "names": {},
   "does": [
    {
     "text": "binary_sensor.night_tariff",
     "cls": "chip sn"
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
     "text": "select.washing_machine_monthly",
     "cls": "chip lt"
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
   "has_trips": false,
   "own_steps": null,
   "row_problems": {
    "tariff.on.when": "binary_sensor.night_tariff is not in Home Assistant any more.",
    "tariff.on.if": "binary_sensor.night_tariff is not in Home Assistant any more.",
    "tariff.on.set": "select.washing_machine_monthly is not in Home Assistant any more.",
    "tariff.off.when": "binary_sensor.night_tariff is not in Home Assistant any more.",
    "tariff.off.if": "binary_sensor.night_tariff is not in Home Assistant any more.",
    "tariff.off.set": "select.washing_machine_monthly is not in Home Assistant any more."
   },
   "steps": [
    {
     "kw": "WHEN",
     "kw_cls": "kw when",
     "parts": [
      {
       "text": "binary_sensor.night_tariff",
       "cls": "chip sn",
       "edit": {
        "id": "tariff.on.when",
        "path": "triggers/0/entity",
        "kind": "entity",
        "role": "sensor"
       }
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
       "text": "Home Assistant starts",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "tariff.on.when"
     ],
     "at": ""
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
       "text": "binary_sensor.night_tariff",
       "cls": "chip sn",
       "edit": {
        "id": "tariff.on.if",
        "path": "condition/entity",
        "kind": "entity",
        "role": "sensor"
       }
      },
      {
       "text": "is",
       "cls": "w"
      },
      {
       "text": "on",
       "cls": "chip"
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "tariff.on.if"
     ],
     "at": ""
    },
    {
     "kw": "THEN",
     "kw_cls": "kw then",
     "parts": [
      {
       "text": "select.washing_machine_monthly",
       "cls": "chip",
       "edit": {
        "id": "tariff.on.set",
        "path": "action/targets",
        "kind": "entities",
        "role": "select"
       }
      },
      {
       "text": "set to",
       "cls": "w"
      },
      {
       "text": "night",
       "cls": "chip"
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "tariff.on.set"
     ],
     "at": ""
    },
    {
     "kw": "WHEN",
     "kw_cls": "kw when",
     "parts": [
      {
       "text": "binary_sensor.night_tariff",
       "cls": "chip sn",
       "edit": {
        "id": "tariff.off.when",
        "path": "triggers/0/entity",
        "kind": "entity",
        "role": "sensor"
       }
      },
      {
       "text": "turns off",
       "cls": "w"
      },
      {
       "text": "· or",
       "cls": "w"
      },
      {
       "text": "Home Assistant starts",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "tariff.off.when"
     ],
     "at": ""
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
       "text": "binary_sensor.night_tariff",
       "cls": "chip sn",
       "edit": {
        "id": "tariff.off.if",
        "path": "condition/entity",
        "kind": "entity",
        "role": "sensor"
       }
      },
      {
       "text": "is",
       "cls": "w"
      },
      {
       "text": "off",
       "cls": "chip"
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "tariff.off.if"
     ],
     "at": ""
    },
    {
     "kw": "THEN",
     "kw_cls": "kw then",
     "parts": [
      {
       "text": "select.washing_machine_monthly",
       "cls": "chip",
       "edit": {
        "id": "tariff.off.set",
        "path": "action/targets",
        "kind": "entities",
        "role": "select"
       }
      },
      {
       "text": "set to",
       "cls": "w"
      },
      {
       "text": "day",
       "cls": "chip"
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "tariff.off.set"
     ],
     "at": ""
    }
   ],
   "rows": [
    {
     "id": "tariff.on.when",
     "kind": "when",
     "triggers": [
      {
       "kind": "state",
       "entity": "binary_sensor.night_tariff",
       "to": "on"
      },
      {
       "kind": "ha_start"
      }
     ]
    },
    {
     "id": "tariff.on.if",
     "kind": "if",
     "condition": {
      "kind": "state",
      "entity": "binary_sensor.night_tariff",
      "is": "on"
     }
    },
    {
     "id": "tariff.on.set",
     "kind": "then",
     "action": {
      "kind": "select",
      "targets": [
       "select.washing_machine_monthly"
      ],
      "params": {
       "option": "night"
      }
     }
    },
    {
     "id": "tariff.off.when",
     "kind": "when",
     "triggers": [
      {
       "kind": "state",
       "entity": "binary_sensor.night_tariff",
       "to": "off"
      },
      {
       "kind": "ha_start"
      }
     ]
    },
    {
     "id": "tariff.off.if",
     "kind": "if",
     "condition": {
      "kind": "state",
      "entity": "binary_sensor.night_tariff",
      "is": "off"
     }
    },
    {
     "id": "tariff.off.set",
     "kind": "then",
     "action": {
      "kind": "select",
      "targets": [
       "select.washing_machine_monthly"
      ],
      "params": {
       "option": "day"
      }
     }
    }
   ],
   "recipe_note": "Made from the Tariff sync recipe. Change a step and this becomes your own copy; the recipe and other automations made from it don’t change.",
   "form": {
    "source": "binary_sensor.night_tariff",
    "selects": [
     "select.washing_machine_monthly"
    ],
    "on_option": "night",
    "off_option": "day",
    "at_start": true
   },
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
   ],
   "made_for_ha": [],
   "house_brightness": {
    "day": 70,
    "evening": 30,
    "night": 10
   },
   "house_from": []
  },
  "landing_stairs": {
   "sections": [],
   "inputs": [],
   "new_inputs": [],
   "recipe_from": null,
   "chip_inputs": {},
   "also": {},
   "cycle": null,
   "pw": [],
   "switch_on": null,
   "replaced": "",
   "id": "landing_stairs",
   "name": "Landing stairs",
   "room": "Staircase",
   "on": true,
   "area_id": "staircase",
   "recipe_id": null,
   "old": "",
   "overrides": {},
   "names": {},
   "does": [
    {
     "text": "When",
     "cls": "w"
    },
    {
     "text": "Staircase Down Motion Sensor",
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
     "text": "Hallway Motion Sensor",
     "cls": "chip sn"
    },
    {
     "text": "turns on",
     "cls": "w"
    },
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
    },
    {
     "text": "→",
     "cls": "w"
    },
    {
     "text": "Staircase LED",
     "cls": "chip lt",
     "edit": {
      "id": "stairs.then",
      "path": "action/targets",
      "kind": "entities",
      "role": "light"
     }
    },
    {
     "text": "Handrail LED",
     "cls": "chip lt",
     "edit": {
      "id": "stairs.then",
      "path": "action/targets",
      "kind": "entities",
      "role": "light"
     }
    },
    {
     "text": "on at",
     "cls": "w"
    },
    {
     "text": "30 %",
     "cls": "chip num",
     "edit": {
      "id": "stairs.then",
      "path": "action/levels/evening",
      "kind": "number",
      "unit": "%",
      "scale": 1,
      "int": true,
      "min": 1,
      "max": 100
     }
    },
    {
     "text": "evening,",
     "cls": "w"
    },
    {
     "text": "10 %",
     "cls": "chip num",
     "edit": {
      "id": "stairs.then",
      "path": "action/levels/night",
      "kind": "number",
      "unit": "%",
      "scale": 1,
      "int": true,
      "min": 1,
      "max": 100
     }
    },
    {
     "text": "night",
     "cls": "w"
    },
    {
     "text": "and",
     "cls": "w"
    },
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
     "cls": "chip num",
     "edit": {
      "id": "stairs.direction",
      "path": "settings/window_s",
      "kind": "number",
      "unit": "s",
      "scale": 1
     }
    },
    {
     "text": "is up, the other way down",
     "cls": "w"
    }
   ],
   "hero": "No trips yet",
   "hero_sub": "",
   "hero_cls": "",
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
     "k": "Today",
     "v": "0 up · 0 down"
    }
   ],
   "log": [],
   "chart": null,
   "trip": {
    "last": null,
    "dots": [],
    "rows": [],
    "summary": "No trips in 24 h",
    "calibration": "With 2.6 m at the bottom: no trip missed, no walk-pasts.",
    "window_s": 30
   },
   "cdown": null,
   "has_trips": true,
   "own_steps": {
    "recipe_id": "staircase",
    "name": "Staircase",
    "can_follow": true,
    "stored": true
   },
   "row_problems": {},
   "steps": [
    {
     "kw": "WHEN",
     "kw_cls": "kw when",
     "parts": [
      {
       "text": "Staircase Down Motion Sensor",
       "cls": "chip sn",
       "edit": {
        "id": "stairs.when",
        "path": "triggers/0/entity",
        "kind": "entity",
        "role": "sensor"
       }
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
       "text": "Hallway Motion Sensor",
       "cls": "chip sn",
       "edit": {
        "id": "stairs.when",
        "path": "triggers/1/entity",
        "kind": "entity",
        "role": "sensor"
       }
      },
      {
       "text": "turns on",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "stairs.when"
     ],
     "at": ""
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
       "cls": "chip",
       "edit": {
        "id": "stairs.if",
        "path": "condition/periods",
        "kind": "periods"
       }
      },
      {
       "text": "or",
       "cls": "w"
      },
      {
       "text": "night",
       "cls": "chip",
       "edit": {
        "id": "stairs.if",
        "path": "condition/periods",
        "kind": "periods"
       }
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "stairs.if"
     ],
     "at": ""
    },
    {
     "kw": "THEN",
     "kw_cls": "kw then",
     "parts": [
      {
       "text": "Staircase LED",
       "cls": "chip lt",
       "edit": {
        "id": "stairs.then",
        "path": "action/targets",
        "kind": "entities",
        "role": "light"
       }
      },
      {
       "text": "Handrail LED",
       "cls": "chip lt",
       "edit": {
        "id": "stairs.then",
        "path": "action/targets",
        "kind": "entities",
        "role": "light"
       }
      },
      {
       "text": "on at",
       "cls": "w"
      },
      {
       "text": "30 %",
       "cls": "chip num",
       "edit": {
        "id": "stairs.then",
        "path": "action/levels/evening",
        "kind": "number",
        "unit": "%",
        "scale": 1,
        "int": true,
        "min": 1,
        "max": 100
       }
      },
      {
       "text": "evening,",
       "cls": "w"
      },
      {
       "text": "10 %",
       "cls": "chip num",
       "edit": {
        "id": "stairs.then",
        "path": "action/levels/night",
        "kind": "number",
        "unit": "%",
        "scale": 1,
        "int": true,
        "min": 1,
        "max": 100
       }
      },
      {
       "text": "night",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "stairs.then"
     ],
     "at": ""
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
       "cls": "chip num",
       "edit": {
        "id": "stairs.direction",
        "path": "settings/window_s",
        "kind": "number",
        "unit": "s",
        "scale": 1
       }
      },
      {
       "text": "is up, the other way down",
       "cls": "w"
      }
     ],
     "note": "Remembers which end saw someone first, through a restart. Every trip shows in Trips.",
     "ind": false,
     "ids": [
      "stairs.direction"
     ],
     "at": ""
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
       "cls": "chip lt",
       "edit": {
        "id": "stairs.up",
        "path": "action/targets",
        "kind": "entities",
        "role": "light"
       }
      },
      {
       "text": "Handrail LED",
       "cls": "chip lt",
       "edit": {
        "id": "stairs.up",
        "path": "action/targets",
        "kind": "entities",
        "role": "light"
       }
      },
      {
       "text": "off",
       "cls": "w"
      },
      {
       "text": "after",
       "cls": "w"
      },
      {
       "text": "10 s",
       "cls": "chip num",
       "edit": {
        "id": "stairs.up",
        "path": "action/after_s",
        "kind": "number",
        "unit": "s",
        "scale": 1
       }
      }
     ],
     "note": "",
     "ind": true,
     "ids": [
      "stairs.up"
     ],
     "at": "stairs.direction/up"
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
       "text": "Staircase LED",
       "cls": "chip lt",
       "edit": {
        "id": "stairs.down_stairs",
        "path": "action/targets",
        "kind": "entities",
        "role": "light"
       }
      },
      {
       "text": "Handrail LED",
       "cls": "chip lt",
       "edit": {
        "id": "stairs.down_stairs",
        "path": "action/targets",
        "kind": "entities",
        "role": "light"
       }
      },
      {
       "text": "off",
       "cls": "w"
      },
      {
       "text": "after",
       "cls": "w"
      },
      {
       "text": "10 s",
       "cls": "chip num",
       "edit": {
        "id": "stairs.down_stairs",
        "path": "action/after_s",
        "kind": "number",
        "unit": "s",
        "scale": 1
       }
      }
     ],
     "note": "",
     "ind": true,
     "ids": [
      "stairs.down_stairs"
     ],
     "at": "stairs.direction/down"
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
       "cls": "chip lt",
       "edit": {
        "id": "stairs.one_end",
        "path": "action/targets",
        "kind": "entities",
        "role": "light"
       }
      },
      {
       "text": "Handrail LED",
       "cls": "chip lt",
       "edit": {
        "id": "stairs.one_end",
        "path": "action/targets",
        "kind": "entities",
        "role": "light"
       }
      },
      {
       "text": "off",
       "cls": "w"
      },
      {
       "text": "after",
       "cls": "w"
      },
      {
       "text": "20 s",
       "cls": "chip num",
       "edit": {
        "id": "stairs.one_end",
        "path": "action/after_s",
        "kind": "number",
        "unit": "s",
        "scale": 1
       }
      }
     ],
     "note": "",
     "ind": true,
     "ids": [
      "stairs.one_end"
     ],
     "at": "stairs.direction/one_end"
    }
   ],
   "rows": [
    {
     "id": "stairs.when",
     "kind": "when",
     "triggers": [
      {
       "kind": "state",
       "entity": "binary_sensor.stairs_bottom",
       "to": "on",
       "from": "off"
      },
      {
       "kind": "state",
       "entity": "binary_sensor.stairs_top",
       "to": "on",
       "from": "off"
      }
     ]
    },
    {
     "id": "stairs.if",
     "kind": "if",
     "condition": {
      "kind": "period",
      "periods": [
       "evening",
       "night"
      ]
     }
    },
    {
     "id": "stairs.then",
     "kind": "then",
     "action": {
      "kind": "light_on",
      "targets": [
       "light.staircase_led",
       "light.fixture_rail_led"
      ],
      "levels": {
       "evening": {
        "light.staircase_led": 30,
        "light.fixture_rail_led": 30
       },
       "night": {
        "light.staircase_led": 10,
        "light.fixture_rail_led": 10
       }
      }
     },
     "settings": {
      "holds": true
     }
    },
    {
     "id": "stairs.direction",
     "kind": "block",
     "block": "direction",
     "settings": {
      "a": "binary_sensor.stairs_bottom",
      "b": "binary_sensor.stairs_top",
      "a_distance": null,
      "a_max_m": 2.6,
      "b_distance": null,
      "b_max_m": 1.5,
      "window_s": 30,
      "did": {
       "up": {
        "evening": "Stairs 30 %",
        "night": "Stairs 10 %"
       },
       "down": {
        "evening": "Stairs 30 %",
        "night": "Stairs 10 %"
       },
       "one_end": "One end only · stairs lit 20 s"
      },
      "say": {
       "up": {
        "evening": {
         "so": "Evening, so the stairs and handrail went to 30 % and off 10 s after.",
         "light": [
          "Stairs 30 %",
          "off 10 s after"
         ]
        },
        "night": {
         "so": "Night, so the stairs and handrail went to 10 % and off 10 s after.",
         "light": [
          "Stairs 10 %",
          "off 10 s after"
         ]
        }
       },
       "down": {
        "evening": {
         "so": "It’s evening, so the stairs and handrail went to 30 % and off 10 s after.",
         "light": [
          "Stairs 30 %",
          "off 10 s after"
         ]
        },
        "night": {
         "so": "It’s night, so the stairs and handrail went to 10 % and off 10 s after.",
         "light": [
          "Stairs 10 %",
          "off 10 s after"
         ]
        }
       },
       "one_end": {
        "evening": {
         "so": "It’s evening, so the stairs go off 20 s later.",
         "light": [
          "Stairs 30 %",
          "off 20 s after"
         ]
        },
        "night": {
         "so": "It’s night, so the stairs go off 20 s later.",
         "light": [
          "Stairs 10 %",
          "off 20 s after"
         ]
        }
       }
      }
     },
     "branches": {
      "up": [
       {
        "id": "stairs.up",
        "kind": "then",
        "action": {
         "kind": "light_off",
         "targets": [
          "light.staircase_led",
          "light.fixture_rail_led"
         ],
         "after_s": 10
        },
        "settings": {
         "holds": true
        }
       }
      ],
      "down": [
       {
        "id": "stairs.down_stairs",
        "kind": "then",
        "action": {
         "kind": "light_off",
         "targets": [
          "light.staircase_led",
          "light.fixture_rail_led"
         ],
         "after_s": 10
        },
        "settings": {
         "holds": true
        }
       }
      ],
      "one_end": [
       {
        "id": "stairs.one_end",
        "kind": "then",
        "action": {
         "kind": "light_off",
         "targets": [
          "light.staircase_led",
          "light.fixture_rail_led"
         ],
         "after_s": 20
        },
        "settings": {
         "holds": true
        }
       }
      ]
     }
    }
   ],
   "recipe_note": "",
   "form": {},
   "fields": [],
   "made_for_ha": [],
   "house_brightness": {
    "day": 70,
    "evening": 30,
    "night": 10
   },
   "house_from": []
  },
  "dryer_presence": {
   "sections": [],
   "inputs": [],
   "new_inputs": [],
   "recipe_from": null,
   "chip_inputs": {},
   "also": {},
   "cycle": null,
   "pw": [],
   "switch_on": null,
   "replaced": "",
   "id": "dryer_presence",
   "name": "Dryer presence",
   "room": "Hallway",
   "on": true,
   "area_id": "hallway",
   "recipe_id": null,
   "old": "",
   "overrides": {},
   "names": {},
   "does": [
    {
     "text": "When",
     "cls": "w"
    },
    {
     "text": "Dryer plug energy",
     "cls": "chip sn"
    },
    {
     "text": "sees someone within",
     "cls": "w"
    },
    {
     "text": "1.5 m",
     "cls": "chip num"
    },
    {
     "text": "→",
     "cls": "w"
    },
    {
     "text": "Hallway LED",
     "cls": "chip lt",
     "edit": {
      "id": "dryer.then",
      "path": "action/targets",
      "kind": "entities",
      "role": "light"
     }
    },
    {
     "text": "on",
     "cls": "w"
    }
   ],
   "hero": "",
   "hero_sub": "",
   "hero_cls": "",
   "facts": [],
   "log": [],
   "chart": null,
   "trip": null,
   "cdown": null,
   "has_trips": false,
   "own_steps": null,
   "row_problems": {
    "dryer.when": "“Within 1.5 m” needs a distance sensor, and none is picked. Pick one, or take the distance limit away. sensor.dryer_plug_energy is not a motion, occupancy or presence sensor, so it can’t see someone. Pick one that is, or take the distance limit away."
   },
   "steps": [
    {
     "kw": "WHEN",
     "kw_cls": "kw when",
     "parts": [
      {
       "text": "Dryer plug energy",
       "cls": "chip sn",
       "edit": {
        "id": "dryer.when",
        "path": "triggers/0/entity",
        "kind": "entity",
        "role": "presence"
       }
      },
      {
       "text": "sees someone within",
       "cls": "w"
      },
      {
       "text": "1.5 m",
       "cls": "chip num",
       "edit": {
        "id": "dryer.when",
        "path": "triggers/0/within_m",
        "kind": "number",
        "unit": "m",
        "scale": 1,
        "int": false,
        "min": 0,
        "max": null
       }
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "dryer.when"
     ],
     "at": ""
    },
    {
     "kw": "THEN",
     "kw_cls": "kw then",
     "parts": [
      {
       "text": "Hallway LED",
       "cls": "chip lt",
       "edit": {
        "id": "dryer.then",
        "path": "action/targets",
        "kind": "entities",
        "role": "light"
       }
      },
      {
       "text": "on",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "dryer.then"
     ],
     "at": ""
    }
   ],
   "rows": [
    {
     "id": "dryer.when",
     "kind": "when",
     "triggers": [
      {
       "kind": "state",
       "entity": "sensor.dryer_plug_energy",
       "to": "on",
       "for_s": 5,
       "within_m": 1.5
      }
     ]
    },
    {
     "id": "dryer.then",
     "kind": "then",
     "action": {
      "kind": "light_on",
      "targets": [
       "light.hallway_led"
      ]
     }
    }
   ],
   "recipe_note": "",
   "form": {},
   "fields": [],
   "made_for_ha": [],
   "house_brightness": {
    "day": 70,
    "evening": 30,
    "night": 10
   },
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
     "key": "power",
     "kind": "entity",
     "default": null,
     "house_key": null
    },
    {
     "key": "energy",
     "kind": "entity",
     "default": null,
     "house_key": null
    },
    {
     "key": "price",
     "kind": "entity",
     "default": null,
     "house_key": null
    },
    {
     "key": "cycle_sensor",
     "kind": "entity",
     "default": null,
     "house_key": null
    },
    {
     "key": "own_cycle",
     "kind": "bool",
     "default": true,
     "house_key": null
    },
    {
     "key": "start_w",
     "kind": "number",
     "default": 10,
     "house_key": null
    },
    {
     "key": "start_min",
     "kind": "number",
     "default": 2,
     "house_key": null
    },
    {
     "key": "idle_w",
     "kind": "number",
     "default": 5,
     "house_key": null
    },
    {
     "key": "finish_min",
     "kind": "number",
     "default": 10,
     "house_key": null
    },
    {
     "key": "finished_min",
     "kind": "number",
     "default": 60,
     "house_key": null
    },
    {
     "key": "lockout_min",
     "kind": "number",
     "default": 5,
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
    },
    {
     "key": "monthly",
     "kind": "bool",
     "default": false,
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
     "key": "top_distance",
     "kind": "entity",
     "default": null,
     "house_key": null
    },
    {
     "key": "top_max_m",
     "kind": "metres",
     "default": 1.5,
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
     "kind": "period_lights",
     "default": {},
     "house_key": null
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
     "kind": "period_lights",
     "default": {},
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
    },
    {
     "key": "sensors_silent",
     "kind": "bool",
     "default": false,
     "house_key": null
    }
   ]
  }
 ],
 "book": {
  "mine": [
   {
    "id": "ha_start",
    "name": "After Home Assistant starts",
    "sub": "not used yet",
    "update": false,
    "used_by": []
   },
   {
    "id": "appliance",
    "name": "Appliance finished",
    "sub": "used by 1 automation",
    "update": false,
    "used_by": [
     "Washing machine"
    ],
    "own_steps": []
   },
   {
    "id": "fan",
    "name": "Fan",
    "sub": "used by 2 automations",
    "update": false,
    "used_by": [
     "Bath fan",
     "Toilet fan"
    ],
    "own_steps": []
   },
   {
    "id": "gentle_curtains",
    "name": "Gentle curtains",
    "sub": "used by 1 automation",
    "update": false,
    "used_by": [
     "Gentle curtains"
    ],
    "own_steps": []
   },
   {
    "id": "motion_light",
    "name": "Motion light",
    "sub": "used by 4 automations",
    "update": false,
    "used_by": [
     "Toilet light",
     "Hallway light",
     "Wardrobe light",
     "Pantry light"
    ],
    "own_steps": []
   },
   {
    "id": "watchdog",
    "name": "Sensor watchdog",
    "sub": "used by 1 automation",
    "update": false,
    "used_by": [
     "Silent battery sensors"
    ],
    "own_steps": []
   },
   {
    "id": "staircase",
    "name": "Staircase",
    "sub": "used by 1 automation",
    "update": true,
    "used_by": [
     "Staircase lights"
    ],
    "own_steps": [
     "Landing stairs"
    ]
   },
   {
    "id": "tariff",
    "name": "Tariff sync",
    "sub": "used by 1 automation",
    "update": false,
    "used_by": [
     "Tariff sync"
    ],
    "own_steps": []
   },
   {
    "id": "wall_switch",
    "name": "Wall switch",
    "sub": "used by 2 automations",
    "update": false,
    "used_by": [
     "Staircase Down Switch",
     "Bathroom switches"
    ],
    "own_steps": []
   }
  ],
  "library": [
   {
    "id": "ha_start",
    "name": "After Home Assistant starts",
    "sub": "Home Assistant starts → wait 5 min → do something",
    "added": true,
    "copy": "ha_start"
   },
   {
    "id": "appliance",
    "name": "Appliance finished",
    "sub": "An appliance finishes → tell someone time, energy and cost",
    "added": true,
    "copy": null
   },
   {
    "id": "fan",
    "name": "Fan",
    "sub": "By hand, or when humidity rises 8 % within 10 min → fan on · off at +5 % above before, or 15 min after the light goes off",
    "added": true,
    "copy": null
   },
   {
    "id": "gentle_curtains",
    "name": "Gentle curtains",
    "sub": "curtains open over 20 min in short moves, slow at first · close over 10 min",
    "added": true,
    "copy": null
   },
   {
    "id": "motion_light",
    "name": "Motion light",
    "sub": "While a sensor sees someone → lights by time of day · off after nobody for 60 s",
    "added": true,
    "copy": null
   },
   {
    "id": "recovery",
    "name": "Power-cycle recovery",
    "sub": "A device looks stuck → power-cycle its plug at most 3 attempts",
    "added": false,
    "copy": null
   },
   {
    "id": "watchdog",
    "name": "Sensor watchdog",
    "sub": "A sensor unavailable for 2 h → tell someone",
    "added": true,
    "copy": null
   },
   {
    "id": "staircase",
    "name": "Staircase",
    "sub": "Evening and night: bottom sensor or top sensor → stair lights on · going down also a light below for 3 min",
    "added": true,
    "copy": null
   },
   {
    "id": "wall_switch",
    "name": "Wall switch",
    "sub": "Each button of a switch → toggle, on, off or brightness steps for lights",
    "added": true,
    "copy": null
   }
  ]
 },
 "recipes_tariff_off": [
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
     "key": "power",
     "kind": "entity",
     "default": null,
     "house_key": null
    },
    {
     "key": "energy",
     "kind": "entity",
     "default": null,
     "house_key": null
    },
    {
     "key": "price",
     "kind": "entity",
     "default": null,
     "house_key": null
    },
    {
     "key": "cycle_sensor",
     "kind": "entity",
     "default": null,
     "house_key": null
    },
    {
     "key": "own_cycle",
     "kind": "bool",
     "default": true,
     "house_key": null
    },
    {
     "key": "start_w",
     "kind": "number",
     "default": 10,
     "house_key": null
    },
    {
     "key": "start_min",
     "kind": "number",
     "default": 2,
     "house_key": null
    },
    {
     "key": "idle_w",
     "kind": "number",
     "default": 5,
     "house_key": null
    },
    {
     "key": "finish_min",
     "kind": "number",
     "default": 10,
     "house_key": null
    },
    {
     "key": "finished_min",
     "kind": "number",
     "default": 60,
     "house_key": null
    },
    {
     "key": "lockout_min",
     "kind": "number",
     "default": 5,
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
    },
    {
     "key": "monthly",
     "kind": "bool",
     "default": false,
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
     "key": "top_distance",
     "kind": "entity",
     "default": null,
     "house_key": null
    },
    {
     "key": "top_max_m",
     "kind": "metres",
     "default": 1.5,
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
     "kind": "period_lights",
     "default": {},
     "house_key": null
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
     "kind": "period_lights",
     "default": {},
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
    },
    {
     "key": "sensors_silent",
     "kind": "bool",
     "default": false,
     "house_key": null
    }
   ]
  }
 ],
 "book_tariff_off": {
  "mine": [
   {
    "id": "ha_start",
    "name": "After Home Assistant starts",
    "sub": "not used yet",
    "update": false,
    "used_by": []
   },
   {
    "id": "appliance",
    "name": "Appliance finished",
    "sub": "used by 1 automation",
    "update": false,
    "used_by": [
     "Washing machine"
    ],
    "own_steps": []
   },
   {
    "id": "fan",
    "name": "Fan",
    "sub": "used by 2 automations",
    "update": false,
    "used_by": [
     "Bath fan",
     "Toilet fan"
    ],
    "own_steps": []
   },
   {
    "id": "gentle_curtains",
    "name": "Gentle curtains",
    "sub": "used by 1 automation",
    "update": false,
    "used_by": [
     "Gentle curtains"
    ],
    "own_steps": []
   },
   {
    "id": "motion_light",
    "name": "Motion light",
    "sub": "used by 4 automations",
    "update": false,
    "used_by": [
     "Toilet light",
     "Hallway light",
     "Wardrobe light",
     "Pantry light"
    ],
    "own_steps": []
   },
   {
    "id": "watchdog",
    "name": "Sensor watchdog",
    "sub": "used by 1 automation",
    "update": false,
    "used_by": [
     "Silent battery sensors"
    ],
    "own_steps": []
   },
   {
    "id": "staircase",
    "name": "Staircase",
    "sub": "used by 1 automation",
    "update": true,
    "used_by": [
     "Staircase lights"
    ],
    "own_steps": [
     "Landing stairs"
    ]
   },
   {
    "id": "tariff",
    "name": "Tariff sync",
    "sub": "used by 1 automation",
    "update": false,
    "used_by": [
     "Tariff sync"
    ],
    "own_steps": []
   },
   {
    "id": "wall_switch",
    "name": "Wall switch",
    "sub": "used by 2 automations",
    "update": false,
    "used_by": [
     "Staircase Down Switch",
     "Bathroom switches"
    ],
    "own_steps": []
   }
  ],
  "library": [
   {
    "id": "ha_start",
    "name": "After Home Assistant starts",
    "sub": "Home Assistant starts → wait 5 min → do something",
    "added": true,
    "copy": "ha_start"
   },
   {
    "id": "appliance",
    "name": "Appliance finished",
    "sub": "An appliance finishes → tell someone time, energy and cost",
    "added": true,
    "copy": null
   },
   {
    "id": "fan",
    "name": "Fan",
    "sub": "By hand, or when humidity rises 8 % within 10 min → fan on · off at +5 % above before, or 15 min after the light goes off",
    "added": true,
    "copy": null
   },
   {
    "id": "gentle_curtains",
    "name": "Gentle curtains",
    "sub": "curtains open over 20 min in short moves, slow at first · close over 10 min",
    "added": true,
    "copy": null
   },
   {
    "id": "motion_light",
    "name": "Motion light",
    "sub": "While a sensor sees someone → lights by time of day · off after nobody for 60 s",
    "added": true,
    "copy": null
   },
   {
    "id": "recovery",
    "name": "Power-cycle recovery",
    "sub": "A device looks stuck → power-cycle its plug at most 3 attempts",
    "added": false,
    "copy": null
   },
   {
    "id": "watchdog",
    "name": "Sensor watchdog",
    "sub": "A sensor unavailable for 2 h → tell someone",
    "added": true,
    "copy": null
   },
   {
    "id": "staircase",
    "name": "Staircase",
    "sub": "Evening and night: bottom sensor or top sensor → stair lights on · going down also a light below for 3 min",
    "added": true,
    "copy": null
   },
   {
    "id": "tariff",
    "name": "Tariff sync",
    "sub": "A tariff on → night off → day · selects",
    "added": true,
    "copy": null
   },
   {
    "id": "wall_switch",
    "name": "Wall switch",
    "sub": "Each button of a switch → toggle, on, off or brightness steps for lights",
    "added": true,
    "copy": null
   }
  ]
 },
 "stairs_update": {
  "recipe_id": "staircase",
  "mine": 1,
  "library": 2,
  "changes": [
   "A new setting: Top sensor counts within, 1.5 m.",
   "The top sensor counts only within its distance."
  ],
  "diff": "--- staircase.yaml (yours)\n+++ staircase.yaml (Library)\n@@ -14,4 +14,7 @@\n   top_distance:     {type: sensor, label: Top sensor distance, optional: true, section: sensors}\n+  top_max_m:        {type: metres, default: 1.5, label: Top sensor counts within, section: sensors,\n+                     help: \"Farther is someone walking past upstairs, not going down.\"}\n",
  "lost": []
 },
 "import_rows": [
  {
   "ha_id": "1000000000001",
   "entity_id": "automation.hallway_motion_light",
   "alias": "Hallway motion light",
   "area_id": "hallway",
   "becomes": "recipe",
   "recipe": "motion_light",
   "note": "blueprint: motion light · Hallway",
   "why": "",
   "preview": [
    {
     "text": "Someone seen → ",
     "cls": ""
    },
    {
     "text": "Hallway LED",
     "cls": "k"
    },
    {
     "text": " by time of day · off after ",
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
   ]
  },
  {
   "ha_id": "1000000000002",
   "entity_id": "automation.kitchen_switch",
   "alias": "Kitchen switch",
   "area_id": "kitchen",
   "becomes": "recipe",
   "recipe": "wall_switch",
   "note": "3 buttons · Kitchen",
   "why": "",
   "preview": [
    {
     "text": "Top: toggle ",
     "cls": ""
    },
    {
     "text": "Kitchen LED",
     "cls": "k"
    }
   ]
  },
  {
   "ha_id": "1000000000003",
   "entity_id": "automation.dryer_notify",
   "alias": "Dryer notify",
   "area_id": null,
   "becomes": "recipe",
   "recipe": "appliance",
   "note": "blueprint: appliance notify · Utility Room",
   "why": "",
   "preview": [
    {
     "text": "Dryer",
     "cls": "k"
    },
    {
     "text": " finishes → tell ",
     "cls": ""
    },
    {
     "text": "Phone",
     "cls": "k"
    }
   ]
  },
  {
   "ha_id": "1000000000004",
   "entity_id": "automation.morning_blinds",
   "alias": "Morning blinds",
   "area_id": "living_room",
   "becomes": "own",
   "recipe": null,
   "note": "time 07:30 → cover open · Bedroom",
   "why": "",
   "preview": [
    {
     "text": "When at ",
     "cls": ""
    },
    {
     "text": "07:30",
     "cls": "k"
    },
    {
     "text": " → ",
     "cls": ""
    },
    {
     "text": "Bedroom Blinds",
     "cls": "k"
    },
    {
     "text": " open",
     "cls": ""
    }
   ]
  },
  {
   "ha_id": "1000000000005",
   "entity_id": "automation.staircase_down_light",
   "alias": "Staircase Down Light",
   "area_id": "staircase",
   "becomes": "already",
   "recipe": null,
   "note": "imported on 12 Dec as “Staircase”",
   "why": "",
   "preview": []
  },
  {
   "ha_id": "1000000000006",
   "entity_id": "automation.garage_fan",
   "alias": "Garage fan",
   "area_id": null,
   "becomes": "unreadable",
   "recipe": null,
   "note": "",
   "why": "a template condition Roomwise can’t read",
   "preview": []
  }
 ],
 "import_line": "34 automations in Home Assistant · 29 Roomwise can read · 3 already in Roomwise",
 "recipe_get": {
  "staircase": {
   "file": "roomwise/recipes/staircase.yaml",
   "text": "recipe: staircase\nname: Staircase\nversion: 3\nfrom: {recipe: staircase, version: 3}\nsections:\n  sensors: {title: Sensors, sub: the order they see you in is the direction}\n  stairs:  {title: The stairs, sub: \"both directions, by time of day\"}\n  down:    {title: Going down, sub: also a light on the 1st floor}\ninputs:\n  bottom:           {type: motion sensor, label: Bottom of the stairs, section: sensors}\n  top:              {type: motion sensor, label: Top of the stairs, section: sensors}\n  bottom_distance:  {type: sensor, label: Bottom sensor’s distance, optional: true, section: sensors}\n  max_m:            {type: metres, default: 2.6, label: Bottom sensor counts within, section: sensors,\n                     help: \"Farther is someone walking past on the 1st floor. 0 m: any distance.\"}\n  top_distance:     {type: sensor, label: Top sensor distance, optional: true, section: sensors}\n  top_max_m:        {type: metres, default: 1.5, label: Top sensor counts within, section: sensors,\n                     help: \"Farther is someone walking past upstairs, not going down.\"}\n  window_s:         {type: seconds, default: 30, least: 1, label: The other sensor within, section: sensors}\n  lights:           {type: lights by time of day, per_light: true, default: {}, label: Lights, section: stairs}\n  off_after_s:      {type: seconds, default: 10, label: Off after you’ve left, section: stairs}\n  one_end_s:        {type: seconds, default: 20, label: \"Only one end saw someone: off after\", section: stairs}\n  down_lights:      {type: lights by time of day, per_light: true, default: {}, label: Lights, optional: true, section: down,\n                     help: \"Not picked. The stairs work without it: going down just lights the stairs.\"}\n  down_for_s:       {type: seconds, default: 180, label: On for, section: down}\n  keep_on_while:    {type: sensor, label: Longer while someone is seen by, help: \"Or nobody: just the minutes.\",\n                     optional: true, section: down}\nsteps:\n  # each sensor counts only within its distance (0 m: any distance), going up and going down\n  - id: stairs.when\n    when:\n      - {sensor: $bottom, to: \"on\", from: \"off\", within: $max_m, distance: $bottom_distance, only_if: $bottom}\n      - {sensor: $top, to: \"on\", from: \"off\", within: $top_max_m, distance: $top_distance, only_if: $top}\n  # the stairs light in the periods that have a light (evening and night while none is picked)\n  - {id: stairs.if, if: {period: \"$lights|periods:evening,night\"}}\n  - {id: stairs.then, then: {light_on: $lights}, holds: true}\n  - id: stairs.direction\n    block: direction\n    with: {a: $bottom, b: $top, a_distance: $bottom_distance, a_max_m: $max_m, b_distance: $top_distance,\n           b_max_m: $top_max_m, window_s: $window_s}\n    words_for: \"$lights|periods:evening,night\"\n    branches:\n      up:\n        - {id: stairs.up, then: {light_off: $lights, after: $off_after_s}, holds: true}\n      down:\n        - {id: stairs.down, then: {light_on: $down_lights, for: $down_for_s, keep_on_while: $keep_on_while}, holds: true,\n           only_if: $down_lights}\n        - {id: stairs.down_stairs, then: {light_off: $lights, after: $off_after_s}, holds: true}\n      one_end:\n        - {id: stairs.one_end, then: {light_off: $lights, after: $one_end_s}, holds: true}\nwords:\n  does: \"{lights|periods:evening,night|and|cap}: {bottom|say:bottom|chip:sn} or {top|say:top|chip:sn} sensor sees someone → {lights|lights_of|chips:lt} on[ · going down also {down_lights|lights_of|chips:lt} for {down_for_s|minutes|chip:num}]\"\n  line: \"{lights|periods:evening,night|and|cap}: stairs + handrail on[ · going down also *{down_lights|lights_of|names}* for *{down_for_s|minutes}*]\"\n  tile: \"Evening and night: {bottom|ph:bottom sensor} or {top|ph:top sensor} → {lights|ph:stair lights} on · going down also {down_lights|ph:a light below} for {down_for_s|minutes|chip:num}\"\n  # the trips' \"what it did\" and the Activity line, as the canvas words each: going up \"Night, so …\",\n  # going down \"It’s night, so …\"\n  outcomes:\n    up:\n      did: \"Stairs {lights|level:@period} %\"\n      say:\n        so: \"{Period}, so the stairs and handrail went to {lights|level:@period} % and off {off_after_s|minutes} after.\"\n        light: [\"Stairs {lights|level:@period} %\", \"off {off_after_s|minutes} after\"]\n    down:\n      did: \"Stairs {lights|level:@period} %[{down_lights|level:@period|any}, {down_lights|lights_of} {down_lights|level:@period} % for {down_for_s|minutes}]\"\n      say:\n        so: \"It’s {period}, so the stairs and handrail went to {lights|level:@period} %[{down_lights|level:@period|any} and the {down_lights|lights_of} to {down_lights|level:@period} % for {down_for_s|minutes}[, longer while {keep_on_while} sees someone].| and off {off_after_s|minutes} after.]\"\n        light: [\"[{down_lights|level:@period|any}{down_lights|lights_of} {down_lights|level:@period} %|Stairs {lights|level:@period} %]\",\n                \"[{down_lights|level:@period|any}for {down_for_s|minutes}|off {off_after_s|minutes} after]\"]\n    one_end:\n      did: \"One end only · stairs lit {one_end_s|minutes}\"\n      say:\n        so: \"It’s {period}, so the stairs go off {one_end_s|minutes} later.\"\n        light: [\"Stairs {lights|level:@period} %\", \"off {one_end_s|minutes} after\"]\n# a 0.2 staircase (version 2 or before) moving to this file: its light lists become lights by time\n# of day, dimmable in the evening and at night at the levels it had (none: the house's), not by day\nupgrade:\n  2:\n    lights: \"$lights|by_period:evening=evening_pct,night=night_pct\"\n    down_lights: \"$down_lights|by_period:evening=down_evening_pct,night=down_night_pct\"\n",
   "problems": [],
   "sections": [
    {
     "key": "sensors",
     "title": "Sensors",
     "sub": "the order they see you in is the direction",
     "inputs": [
      "bottom",
      "top",
      "bottom_distance",
      "max_m",
      "top_distance",
      "top_max_m",
      "window_s"
     ]
    },
    {
     "key": "stairs",
     "title": "The stairs",
     "sub": "both directions, by time of day",
     "inputs": [
      "lights",
      "off_after_s",
      "one_end_s"
     ]
    },
    {
     "key": "down",
     "title": "Going down",
     "sub": "also a light on the 1st floor",
     "inputs": [
      "down_lights",
      "down_for_s",
      "keep_on_while"
     ]
    }
   ],
   "inputs": [
    {
     "key": "bottom",
     "kind": "motion sensor",
     "default": null,
     "label": "Bottom of the stairs",
     "help": "",
     "section": "sensors",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "top",
     "kind": "motion sensor",
     "default": null,
     "label": "Top of the stairs",
     "help": "",
     "section": "sensors",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "bottom_distance",
     "kind": "sensor",
     "default": null,
     "label": "Bottom sensor’s distance",
     "help": "",
     "section": "sensors",
     "optional": true,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "max_m",
     "kind": "metres",
     "default": 2.6,
     "label": "Bottom sensor counts within",
     "help": "Farther is someone walking past on the 1st floor. 0 m: any distance.",
     "section": "sensors",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "top_distance",
     "kind": "sensor",
     "default": null,
     "label": "Top sensor distance",
     "help": "",
     "section": "sensors",
     "optional": true,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "top_max_m",
     "kind": "metres",
     "default": 1.5,
     "label": "Top sensor counts within",
     "help": "Farther is someone walking past upstairs, not going down.",
     "section": "sensors",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "window_s",
     "kind": "seconds",
     "default": 30,
     "label": "The other sensor within",
     "help": "",
     "section": "sensors",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": 1,
     "options": [],
     "per_light": false
    },
    {
     "key": "lights",
     "kind": "lights by time of day",
     "default": {},
     "label": "Lights",
     "help": "",
     "section": "stairs",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": true
    },
    {
     "key": "off_after_s",
     "kind": "seconds",
     "default": 10,
     "label": "Off after you’ve left",
     "help": "",
     "section": "stairs",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "one_end_s",
     "kind": "seconds",
     "default": 20,
     "label": "Only one end saw someone: off after",
     "help": "",
     "section": "stairs",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "down_lights",
     "kind": "lights by time of day",
     "default": {},
     "label": "Lights",
     "help": "Not picked. The stairs work without it: going down just lights the stairs.",
     "section": "down",
     "optional": true,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": true
    },
    {
     "key": "down_for_s",
     "kind": "seconds",
     "default": 180,
     "label": "On for",
     "help": "",
     "section": "down",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "keep_on_while",
     "kind": "sensor",
     "default": null,
     "label": "Longer while someone is seen by",
     "help": "Or nobody: just the minutes.",
     "section": "down",
     "optional": true,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    }
   ],
   "template_steps": [
    {
     "id": "stairs.when",
     "kind": "when",
     "triggers": [
      {
       "kind": "state",
       "entity": "$bottom",
       "to": "on",
       "from": "off",
       "within_m": "$max_m",
       "distance": "$bottom_distance"
      },
      {
       "kind": "state",
       "entity": "$top",
       "to": "on",
       "from": "off",
       "within_m": "$top_max_m",
       "distance": "$top_distance"
      }
     ]
    },
    {
     "id": "stairs.if",
     "kind": "if",
     "condition": {
      "kind": "period",
      "periods": [
       "$lights|periods:evening,night"
      ]
     }
    },
    {
     "id": "stairs.then",
     "kind": "then",
     "action": {
      "kind": "light_on",
      "targets": [
       "$lights"
      ]
     },
     "settings": {
      "holds": true
     }
    },
    {
     "id": "stairs.direction",
     "kind": "block",
     "block": "direction",
     "settings": {
      "a": "$bottom",
      "b": "$top",
      "a_distance": "$bottom_distance",
      "a_max_m": "$max_m",
      "b_distance": "$top_distance",
      "b_max_m": "$top_max_m",
      "window_s": "$window_s"
     },
     "branches": {
      "up": [
       {
        "id": "stairs.up",
        "kind": "then",
        "action": {
         "kind": "light_off",
         "targets": [
          "$lights"
         ],
         "after_s": "$off_after_s"
        },
        "settings": {
         "holds": true
        }
       }
      ],
      "down": [
       {
        "id": "stairs.down",
        "kind": "then",
        "action": {
         "kind": "light_on",
         "targets": [
          "$down_lights"
         ],
         "for_s": "$down_for_s",
         "keep_on_while": "$keep_on_while"
        },
        "settings": {
         "holds": true
        }
       },
       {
        "id": "stairs.down_stairs",
        "kind": "then",
        "action": {
         "kind": "light_off",
         "targets": [
          "$lights"
         ],
         "after_s": "$off_after_s"
        },
        "settings": {
         "holds": true
        }
       }
      ],
      "one_end": [
       {
        "id": "stairs.one_end",
        "kind": "then",
        "action": {
         "kind": "light_off",
         "targets": [
          "$lights"
         ],
         "after_s": "$one_end_s"
        },
        "settings": {
         "holds": true
        }
       }
      ]
     }
    }
   ],
   "steps": [
    {
     "kw": "WHEN",
     "kw_cls": "kw when",
     "parts": [
      {
       "text": "Bottom of the stairs",
       "cls": "chip ph",
       "edit": {
        "id": "stairs.when",
        "path": "triggers/0/entity",
        "kind": "entity",
        "role": "presence",
        "blank": "bottom"
       }
      },
      {
       "text": "sees someone within",
       "cls": "w"
      },
      {
       "text": "Bottom sensor counts within",
       "cls": "chip ph",
       "edit": {
        "id": "stairs.when",
        "path": "triggers/0/within_m",
        "kind": "number",
        "unit": "m",
        "scale": 1,
        "int": false,
        "min": 0,
        "max": null,
        "blank": "max_m"
       }
      },
      {
       "text": "· or",
       "cls": "w"
      },
      {
       "text": "Top of the stairs",
       "cls": "chip ph",
       "edit": {
        "id": "stairs.when",
        "path": "triggers/1/entity",
        "kind": "entity",
        "role": "presence",
        "blank": "top"
       }
      },
      {
       "text": "sees someone within",
       "cls": "w"
      },
      {
       "text": "Top sensor counts within",
       "cls": "chip ph",
       "edit": {
        "id": "stairs.when",
        "path": "triggers/1/within_m",
        "kind": "number",
        "unit": "m",
        "scale": 1,
        "int": false,
        "min": 0,
        "max": null,
        "blank": "top_max_m"
       }
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "stairs.when"
     ],
     "at": ""
    },
    {
     "kw": "IF",
     "kw_cls": "kw if",
     "parts": [
      {
       "text": "it is a time of day with lights in",
       "cls": "w"
      },
      {
       "text": "Lights",
       "cls": "chip ph",
       "edit": {
        "id": "stairs.if",
        "path": "condition/periods",
        "kind": "periods",
        "blank": "lights"
       }
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "stairs.if"
     ],
     "at": ""
    },
    {
     "kw": "THEN",
     "kw_cls": "kw then",
     "parts": [
      {
       "text": "Lights",
       "cls": "chip ph",
       "edit": {
        "id": "stairs.then",
        "path": "action/targets",
        "kind": "entities",
        "role": "light",
        "blank": "lights"
       }
      },
      {
       "text": "on",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "stairs.then"
     ],
     "at": ""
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
       "text": "The other sensor within",
       "cls": "chip ph",
       "edit": {
        "id": "stairs.direction",
        "path": "settings/window_s",
        "kind": "number",
        "unit": "s",
        "scale": 1,
        "blank": "window_s"
       }
      },
      {
       "text": "is up, the other way down",
       "cls": "w"
      }
     ],
     "note": "Remembers which end saw someone first, through a restart. Every trip shows in Trips.",
     "ind": false,
     "ids": [
      "stairs.direction"
     ],
     "at": ""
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
       "text": "Lights",
       "cls": "chip ph",
       "edit": {
        "id": "stairs.up",
        "path": "action/targets",
        "kind": "entities",
        "role": "light",
        "blank": "lights"
       }
      },
      {
       "text": "off",
       "cls": "w"
      },
      {
       "text": "after",
       "cls": "w"
      },
      {
       "text": "Off after you’ve left",
       "cls": "chip ph",
       "edit": {
        "id": "stairs.up",
        "path": "action/after_s",
        "kind": "number",
        "unit": "s",
        "scale": 1,
        "blank": "off_after_s"
       }
      }
     ],
     "note": "",
     "ind": true,
     "ids": [
      "stairs.up"
     ],
     "at": "stairs.direction/up"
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
       "text": "Going down · Lights",
       "cls": "chip ph",
       "edit": {
        "id": "stairs.down",
        "path": "action/targets",
        "kind": "entities",
        "role": "light",
        "blank": "down_lights"
       }
      },
      {
       "text": "on",
       "cls": "w"
      },
      {
       "text": "for",
       "cls": "w"
      },
      {
       "text": "On for",
       "cls": "chip ph",
       "edit": {
        "id": "stairs.down",
        "path": "action/for_s",
        "kind": "number",
        "unit": "min",
        "scale": 60,
        "blank": "down_for_s"
       }
      },
      {
       "text": "· longer while",
       "cls": "w"
      },
      {
       "text": "Longer while someone is seen by",
       "cls": "chip ph",
       "edit": {
        "id": "stairs.down",
        "path": "action/keep_on_while",
        "kind": "entity",
        "role": "presence",
        "blank": "keep_on_while"
       }
      },
      {
       "text": "sees someone · stairs off after",
       "cls": "w"
      },
      {
       "text": "Off after you’ve left",
       "cls": "chip ph",
       "edit": {
        "id": "stairs.down_stairs",
        "path": "action/after_s",
        "kind": "number",
        "unit": "s",
        "scale": 1,
        "blank": "off_after_s"
       }
      }
     ],
     "note": "",
     "ind": true,
     "ids": [
      "stairs.down",
      "stairs.down_stairs"
     ],
     "at": "stairs.direction/down"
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
       "text": "Lights",
       "cls": "chip ph",
       "edit": {
        "id": "stairs.one_end",
        "path": "action/targets",
        "kind": "entities",
        "role": "light",
        "blank": "lights"
       }
      },
      {
       "text": "off",
       "cls": "w"
      },
      {
       "text": "after",
       "cls": "w"
      },
      {
       "text": "Only one end saw someone: off after",
       "cls": "chip ph",
       "edit": {
        "id": "stairs.one_end",
        "path": "action/after_s",
        "kind": "number",
        "unit": "s",
        "scale": 1,
        "blank": "one_end_s"
       }
      }
     ],
     "note": "",
     "ind": true,
     "ids": [
      "stairs.one_end"
     ],
     "at": "stairs.direction/one_end"
    }
   ],
   "labels": {
    "bottom": "Bottom of the stairs",
    "top": "Top of the stairs",
    "bottom_distance": "Bottom sensor’s distance",
    "max_m": "Bottom sensor counts within",
    "top_distance": "Top sensor distance",
    "top_max_m": "Top sensor counts within",
    "window_s": "The other sensor within",
    "lights": "Lights",
    "off_after_s": "Off after you’ve left",
    "one_end_s": "Only one end saw someone: off after",
    "down_lights": "Going down · Lights",
    "down_for_s": "On for",
    "keep_on_while": "Longer while someone is seen by"
   },
   "model": {
    "id": "staircase",
    "name": "Staircase",
    "version": 3,
    "from": [
     "staircase",
     3
    ],
    "next_id": 1,
    "sections": [
     {
      "key": "sensors",
      "title": "Sensors",
      "sub": "the order they see you in is the direction"
     },
     {
      "key": "stairs",
      "title": "The stairs",
      "sub": "both directions, by time of day"
     },
     {
      "key": "down",
      "title": "Going down",
      "sub": "also a light on the 1st floor"
     }
    ],
    "inputs": [
     {
      "key": "bottom",
      "kind": "motion sensor",
      "default": null,
      "label": "Bottom of the stairs",
      "help": "",
      "section": "sensors",
      "optional": false,
      "placeholder": null,
      "pair": null,
      "least": null,
      "options": [],
      "per_light": false
     },
     {
      "key": "top",
      "kind": "motion sensor",
      "default": null,
      "label": "Top of the stairs",
      "help": "",
      "section": "sensors",
      "optional": false,
      "placeholder": null,
      "pair": null,
      "least": null,
      "options": [],
      "per_light": false
     },
     {
      "key": "bottom_distance",
      "kind": "sensor",
      "default": null,
      "label": "Bottom sensor’s distance",
      "help": "",
      "section": "sensors",
      "optional": true,
      "placeholder": null,
      "pair": null,
      "least": null,
      "options": [],
      "per_light": false
     },
     {
      "key": "max_m",
      "kind": "metres",
      "default": 2.6,
      "label": "Bottom sensor counts within",
      "help": "Farther is someone walking past on the 1st floor. 0 m: any distance.",
      "section": "sensors",
      "optional": false,
      "placeholder": null,
      "pair": null,
      "least": null,
      "options": [],
      "per_light": false
     },
     {
      "key": "top_distance",
      "kind": "sensor",
      "default": null,
      "label": "Top sensor distance",
      "help": "",
      "section": "sensors",
      "optional": true,
      "placeholder": null,
      "pair": null,
      "least": null,
      "options": [],
      "per_light": false
     },
     {
      "key": "top_max_m",
      "kind": "metres",
      "default": 1.5,
      "label": "Top sensor counts within",
      "help": "Farther is someone walking past upstairs, not going down.",
      "section": "sensors",
      "optional": false,
      "placeholder": null,
      "pair": null,
      "least": null,
      "options": [],
      "per_light": false
     },
     {
      "key": "window_s",
      "kind": "seconds",
      "default": 30,
      "label": "The other sensor within",
      "help": "",
      "section": "sensors",
      "optional": false,
      "placeholder": null,
      "pair": null,
      "least": 1,
      "options": [],
      "per_light": false
     },
     {
      "key": "lights",
      "kind": "lights by time of day",
      "default": {},
      "label": "Lights",
      "help": "",
      "section": "stairs",
      "optional": false,
      "placeholder": null,
      "pair": null,
      "least": null,
      "options": [],
      "per_light": true
     },
     {
      "key": "off_after_s",
      "kind": "seconds",
      "default": 10,
      "label": "Off after you’ve left",
      "help": "",
      "section": "stairs",
      "optional": false,
      "placeholder": null,
      "pair": null,
      "least": null,
      "options": [],
      "per_light": false
     },
     {
      "key": "one_end_s",
      "kind": "seconds",
      "default": 20,
      "label": "Only one end saw someone: off after",
      "help": "",
      "section": "stairs",
      "optional": false,
      "placeholder": null,
      "pair": null,
      "least": null,
      "options": [],
      "per_light": false
     },
     {
      "key": "down_lights",
      "kind": "lights by time of day",
      "default": {},
      "label": "Lights",
      "help": "Not picked. The stairs work without it: going down just lights the stairs.",
      "section": "down",
      "optional": true,
      "placeholder": null,
      "pair": null,
      "least": null,
      "options": [],
      "per_light": true
     },
     {
      "key": "down_for_s",
      "kind": "seconds",
      "default": 180,
      "label": "On for",
      "help": "",
      "section": "down",
      "optional": false,
      "placeholder": null,
      "pair": null,
      "least": null,
      "options": [],
      "per_light": false
     },
     {
      "key": "keep_on_while",
      "kind": "sensor",
      "default": null,
      "label": "Longer while someone is seen by",
      "help": "Or nobody: just the minutes.",
      "section": "down",
      "optional": true,
      "placeholder": null,
      "pair": null,
      "least": null,
      "options": [],
      "per_light": false
     }
    ],
    "steps": [
     {
      "id": "stairs.when",
      "when": [
       {
        "sensor": "$bottom",
        "to": "on",
        "from": "off",
        "within": "$max_m",
        "distance": "$bottom_distance",
        "only_if": "$bottom"
       },
       {
        "sensor": "$top",
        "to": "on",
        "from": "off",
        "within": "$top_max_m",
        "distance": "$top_distance",
        "only_if": "$top"
       }
      ]
     },
     {
      "id": "stairs.if",
      "if": {
       "period": "$lights|periods:evening,night"
      }
     },
     {
      "id": "stairs.then",
      "then": {
       "light_on": "$lights"
      },
      "holds": true
     },
     {
      "id": "stairs.direction",
      "block": "direction",
      "with": {
       "a": "$bottom",
       "b": "$top",
       "a_distance": "$bottom_distance",
       "a_max_m": "$max_m",
       "b_distance": "$top_distance",
       "b_max_m": "$top_max_m",
       "window_s": "$window_s"
      },
      "words_for": "$lights|periods:evening,night",
      "branches": {
       "up": [
        {
         "id": "stairs.up",
         "then": {
          "light_off": "$lights",
          "after": "$off_after_s"
         },
         "holds": true
        }
       ],
       "down": [
        {
         "id": "stairs.down",
         "then": {
          "light_on": "$down_lights",
          "for": "$down_for_s",
          "keep_on_while": "$keep_on_while"
         },
         "holds": true,
         "only_if": "$down_lights"
        },
        {
         "id": "stairs.down_stairs",
         "then": {
          "light_off": "$lights",
          "after": "$off_after_s"
         },
         "holds": true
        }
       ],
       "one_end": [
        {
         "id": "stairs.one_end",
         "then": {
          "light_off": "$lights",
          "after": "$one_end_s"
         },
         "holds": true
        }
       ]
      }
     }
    ],
    "makes": {},
    "words": {
     "does": "{lights|periods:evening,night|and|cap}: {bottom|say:bottom|chip:sn} or {top|say:top|chip:sn} sensor sees someone → {lights|lights_of|chips:lt} on[ · going down also {down_lights|lights_of|chips:lt} for {down_for_s|minutes|chip:num}]",
     "line": "{lights|periods:evening,night|and|cap}: stairs + handrail on[ · going down also *{down_lights|lights_of|names}* for *{down_for_s|minutes}*]",
     "tile": "Evening and night: {bottom|ph:bottom sensor} or {top|ph:top sensor} → {lights|ph:stair lights} on · going down also {down_lights|ph:a light below} for {down_for_s|minutes|chip:num}",
     "outcomes": {
      "up": {
       "did": "Stairs {lights|level:@period} %",
       "say": {
        "so": "{Period}, so the stairs and handrail went to {lights|level:@period} % and off {off_after_s|minutes} after.",
        "light": [
         "Stairs {lights|level:@period} %",
         "off {off_after_s|minutes} after"
        ]
       }
      },
      "down": {
       "did": "Stairs {lights|level:@period} %[{down_lights|level:@period|any}, {down_lights|lights_of} {down_lights|level:@period} % for {down_for_s|minutes}]",
       "say": {
        "so": "It’s {period}, so the stairs and handrail went to {lights|level:@period} %[{down_lights|level:@period|any} and the {down_lights|lights_of} to {down_lights|level:@period} % for {down_for_s|minutes}[, longer while {keep_on_while} sees someone].| and off {off_after_s|minutes} after.]",
        "light": [
         "[{down_lights|level:@period|any}{down_lights|lights_of} {down_lights|level:@period} %|Stairs {lights|level:@period} %]",
         "[{down_lights|level:@period|any}for {down_for_s|minutes}|off {off_after_s|minutes} after]"
        ]
       }
      },
      "one_end": {
       "did": "One end only · stairs lit {one_end_s|minutes}",
       "say": {
        "so": "It’s {period}, so the stairs go off {one_end_s|minutes} later.",
        "light": [
         "Stairs {lights|level:@period} %",
         "off {one_end_s|minutes} after"
        ]
       }
      }
     }
    },
    "upgrade": {
     "2": {
      "lights": "$lights|by_period:evening=evening_pct,night=night_pct",
      "down_lights": "$down_lights|by_period:evening=down_evening_pct,night=down_night_pct"
     }
    }
   },
   "words": {
    "does": "{lights|periods:evening,night|and|cap}: {bottom|say:bottom|chip:sn} or {top|say:top|chip:sn} sensor sees someone → {lights|lights_of|chips:lt} on[ · going down also {down_lights|lights_of|chips:lt} for {down_for_s|minutes|chip:num}]",
    "line": "{lights|periods:evening,night|and|cap}: stairs + handrail on[ · going down also *{down_lights|lights_of|names}* for *{down_for_s|minutes}*]",
    "tile": "Evening and night: {bottom|ph:bottom sensor} or {top|ph:top sensor} → {lights|ph:stair lights} on · going down also {down_lights|ph:a light below} for {down_for_s|minutes|chip:num}",
    "outcomes": {
     "up": {
      "did": "Stairs {lights|level:@period} %",
      "say": {
       "so": "{Period}, so the stairs and handrail went to {lights|level:@period} % and off {off_after_s|minutes} after.",
       "light": [
        "Stairs {lights|level:@period} %",
        "off {off_after_s|minutes} after"
       ]
      }
     },
     "down": {
      "did": "Stairs {lights|level:@period} %[{down_lights|level:@period|any}, {down_lights|lights_of} {down_lights|level:@period} % for {down_for_s|minutes}]",
      "say": {
       "so": "It’s {period}, so the stairs and handrail went to {lights|level:@period} %[{down_lights|level:@period|any} and the {down_lights|lights_of} to {down_lights|level:@period} % for {down_for_s|minutes}[, longer while {keep_on_while} sees someone].| and off {off_after_s|minutes} after.]",
       "light": [
        "[{down_lights|level:@period|any}{down_lights|lights_of} {down_lights|level:@period} %|Stairs {lights|level:@period} %]",
        "[{down_lights|level:@period|any}for {down_for_s|minutes}|off {off_after_s|minutes} after]"
       ]
      }
     },
     "one_end": {
      "did": "One end only · stairs lit {one_end_s|minutes}",
      "say": {
       "so": "It’s {period}, so the stairs go off {one_end_s|minutes} later.",
       "light": [
        "Stairs {lights|level:@period} %",
        "off {one_end_s|minutes} after"
       ]
      }
     }
    }
   },
   "preview": [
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
   "preview_of": "Staircase lights",
   "used_by": [
    "Staircase lights"
   ],
   "update": {
    "recipe_id": "staircase",
    "mine": 1,
    "library": 2,
    "changes": [
     "A new setting: Top sensor counts within, 1.5 m.",
     "The top sensor counts only within its distance."
    ],
    "diff": "--- staircase.yaml (yours)\n+++ staircase.yaml (Library)\n@@ -14,4 +14,7 @@\n   top_distance:     {type: sensor, label: Top sensor distance, optional: true, section: sensors}\n+  top_max_m:        {type: metres, default: 1.5, label: Top sensor counts within, section: sensors,\n+                     help: \"Farther is someone walking past upstairs, not going down.\"}\n",
    "lost": []
   }
  },
  "fan": {
   "file": "roomwise/recipes/fan.yaml",
   "text": "recipe: fan\nname: Fan\nversion: 1\nfrom: {recipe: fan, version: 1}\nsections:\n  devices:  {title: Devices}\n  turn_on:  {title: Turn on, sub: \"either way, or both\"}\n  turn_off: {title: Turn off, sub: the rule depends on how it came on}\ninputs:\n  fan:               {type: fan, label: Fan, section: devices}\n  humidity:          {type: sensor, label: Humidity, optional: true, section: devices}\n  light:             {type: light, label: The room’s light, help: its going off starts the clear-the-air countdown, section: devices}\n  by_hand:           {type: on/off, default: true, label: By hand, section: turn_on,\n                      help: The wall switch or the fan itself. Roomwise then only decides when to turn it off.}\n  auto_rise_by:      {type: percent, default: 8, label: Rises by, pair: auto_within_s, section: turn_on,\n                      help: \"A bath or shower. The humidity from before the rise is remembered.\"}\n  auto_within_s:     {type: seconds, default: 600, label: Within, section: turn_on}\n  auto_level:        {type: percent, default: 75, label: Or reaches, help: \"Either can be off: set it to 0.\", section: turn_on}\n  margin:            {type: percent, default: 5, label: \"Back to before, plus\", section: turn_off,\n                      help: \"Off when the humidity is back to where it was before, plus a margin — it never gets quite back.\"}\n  after_s:           {type: seconds, default: 900, least: 1, label: After the light goes off, section: turn_off,\n                      help: \"Light never on: counted from when the fan started. Light on again: the countdown waits.\"}\n  max_s:             {type: seconds, default: 3600, least: 1, label: \"At most, whatever the rule\", section: turn_off,\n                      help: So a light left on can’t run the fan for ever.}\n  handover_by:       {type: percent, label: Counts as a real rise from, pair: handover_within_s, optional: true, section: turn_off,\n                      help: \"That hands over to the humidity rule. Smaller changes, like a person in a small room, are ignored. Same as the automatic-on rise unless changed.\"}\n  handover_within_s: {type: seconds, label: Within, optional: true, section: turn_off}\n  start_event:       {type: trigger, label: Count down from, help: \"Empty: the light goes off.\", optional: true, section: turn_off}\n  on_light_back:     {type: choice, default: cancel, options: [cancel, restart], label: The light on again, section: turn_off}\nsteps:\n  # by hand: the fan turned on at the wall or itself; automatically: the humidity rises or reaches\n  # the level (either may be off: 0). A fan with no humidity sensor has no fan-on rows.\n  - id: fan.when\n    when:\n      - {sensor: $fan, to: \"on\", by_hand: true, only_if: $by_hand}\n      - {rise: $humidity, by: $auto_rise_by, within: $auto_within_s, only_if: [$humidity, $auto_rise_by]}\n      - {level: $humidity, above: $auto_level, only_if: [$humidity, $auto_level]}\n  - {id: fan.if_rose, if: {trigger: [rise, level]}, only_if: [$humidity, [$auto_rise_by, $auto_level]]}\n  - {id: fan.then, then: {turn_on: $fan}, holds: true, only_if: [$humidity, [$auto_rise_by, $auto_level]]}\n  - id: fan.rule\n    block: fan_rule\n    with: {fan: $fan, humidity: $humidity, light: $light, name: $automation_name, by_hand: $by_hand,\n           auto_rise_by: $auto_rise_by, auto_within_s: $auto_within_s, auto_level: $auto_level, margin: $margin,\n           after_s: $after_s, max_s: $max_s, handover_by: $handover_by, handover_within_s: $handover_within_s,\n           start_event: $start_event, on_light_back: $on_light_back}\n    branches:\n      rise:    [{id: fan.rise, then: {turn_off: $fan}, holds: true}]\n      by_hand: [{id: fan.by_hand, then: {turn_off: $fan}, holds: true}]\n      at_most: [{id: fan.at_most, then: {turn_off: $fan}, holds: true}]\nwords:\n  # how it came on, the fan, how it goes off; AUTO: a humidity sensor and a rise or a level (0: off)\n  parts:\n    turns: \"[{.to|is:off}goes off|[{.to|is:on}comes on|changes]]\"\n  does: \"[{humidity|any}{auto_rise_by|any:auto_level}[{by_hand|is:false}When|By hand, or when] {humidity|chip:sn} [{auto_rise_by|any}rises {auto_rise_by} within {auto_within_s|minutes|chip:num}|reaches {auto_level}] →|Turned on by hand →] {fan|chip:fn} [{humidity|any}{auto_rise_by|any:auto_level}on · off at {margin|plus|chip:num} above before[{by_hand|is:false}|, or {after_s|minutes|chip:num} after [{start_event|not}[{light|not}the fan starts|the light goes off]|[{start_event|items|pluck:entity|same:light}[{light|not}the fan starts|the light {start_event|items|each:turns}]|{start_event}]]]|off {after_s|minutes|chip:num} after [{light|any}{start_event|not}{light|chip:lt} goes off|[{start_event|not}[{light|not}the fan starts|the light goes off]|[{start_event|items|pluck:entity|same:light}[{light|not}the fan starts|the light {start_event|items|each:turns}]|{start_event}]]]] · at most {max_s|minutes|chip:num}\"\n  line: \"[{humidity|any}{auto_rise_by|any:auto_level}[{by_hand|is:false}Humidity|By hand, or humidity] [{auto_rise_by|any}rises *{auto_rise_by}* in *{auto_within_s|minutes}*|reaches *{auto_level}*] → fan on · off at *{margin|plus}*[{by_hand|is:false}|, or *{after_s|minutes}* after [{start_event|not}[{light|not}the fan starts|the light goes off]|[{start_event|items|pluck:entity|same:light}[{light|not}the fan starts|the light {start_event|items|each:turns}]|{start_event}]]]|By hand → off *{after_s|minutes}* after [{start_event|not}[{light|not}the fan starts|the light goes off]|[{start_event|items|pluck:entity|same:light}[{light|not}the fan starts|the light {start_event|items|each:turns}]|{start_event}]] · at most *{max_s|minutes}*]\"\n  tile: \"By hand, or when {humidity|ph:humidity} rises {auto_rise_by} within {auto_within_s|minutes|chip:num} → {fan|ph:fan} on · off at {margin|plus|chip:num} above before, or {after_s|minutes|chip:num} after {light|ph:the light} goes off\"\n",
   "problems": [],
   "sections": [
    {
     "key": "devices",
     "title": "Devices",
     "sub": "",
     "inputs": [
      "fan",
      "humidity",
      "light"
     ]
    },
    {
     "key": "turn_on",
     "title": "Turn on",
     "sub": "either way, or both",
     "inputs": [
      "by_hand",
      "auto_rise_by",
      "auto_within_s",
      "auto_level"
     ]
    },
    {
     "key": "turn_off",
     "title": "Turn off",
     "sub": "the rule depends on how it came on",
     "inputs": [
      "margin",
      "after_s",
      "max_s",
      "handover_by",
      "handover_within_s",
      "start_event",
      "on_light_back"
     ]
    }
   ],
   "inputs": [
    {
     "key": "fan",
     "kind": "fan",
     "default": null,
     "label": "Fan",
     "help": "",
     "section": "devices",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "humidity",
     "kind": "sensor",
     "default": null,
     "label": "Humidity",
     "help": "",
     "section": "devices",
     "optional": true,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "light",
     "kind": "light",
     "default": null,
     "label": "The room’s light",
     "help": "its going off starts the clear-the-air countdown",
     "section": "devices",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "by_hand",
     "kind": "on/off",
     "default": true,
     "label": "By hand",
     "help": "The wall switch or the fan itself. Roomwise then only decides when to turn it off.",
     "section": "turn_on",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "auto_rise_by",
     "kind": "percent",
     "default": 8,
     "label": "Rises by",
     "help": "A bath or shower. The humidity from before the rise is remembered.",
     "section": "turn_on",
     "optional": false,
     "placeholder": null,
     "pair": "auto_within_s",
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "auto_within_s",
     "kind": "seconds",
     "default": 600,
     "label": "Within",
     "help": "",
     "section": "turn_on",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "auto_level",
     "kind": "percent",
     "default": 75,
     "label": "Or reaches",
     "help": "Either can be off: set it to 0.",
     "section": "turn_on",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "margin",
     "kind": "percent",
     "default": 5,
     "label": "Back to before, plus",
     "help": "Off when the humidity is back to where it was before, plus a margin — it never gets quite back.",
     "section": "turn_off",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "after_s",
     "kind": "seconds",
     "default": 900,
     "label": "After the light goes off",
     "help": "Light never on: counted from when the fan started. Light on again: the countdown waits.",
     "section": "turn_off",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": 1,
     "options": [],
     "per_light": false
    },
    {
     "key": "max_s",
     "kind": "seconds",
     "default": 3600,
     "label": "At most, whatever the rule",
     "help": "So a light left on can’t run the fan for ever.",
     "section": "turn_off",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": 1,
     "options": [],
     "per_light": false
    },
    {
     "key": "handover_by",
     "kind": "percent",
     "default": null,
     "label": "Counts as a real rise from",
     "help": "That hands over to the humidity rule. Smaller changes, like a person in a small room, are ignored. Same as the automatic-on rise unless changed.",
     "section": "turn_off",
     "optional": true,
     "placeholder": null,
     "pair": "handover_within_s",
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "handover_within_s",
     "kind": "seconds",
     "default": null,
     "label": "Within",
     "help": "",
     "section": "turn_off",
     "optional": true,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "start_event",
     "kind": "trigger",
     "default": null,
     "label": "Count down from",
     "help": "Empty: the light goes off.",
     "section": "turn_off",
     "optional": true,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "on_light_back",
     "kind": "choice",
     "default": "cancel",
     "label": "The light on again",
     "help": "",
     "section": "turn_off",
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [
      "cancel",
      "restart"
     ],
     "per_light": false
    }
   ],
   "template_steps": [
    {
     "id": "fan.when",
     "kind": "when",
     "triggers": [
      {
       "kind": "state",
       "entity": "$fan",
       "to": "on",
       "by_hand": true
      },
      {
       "kind": "rise",
       "entity": "$humidity",
       "by": "$auto_rise_by",
       "within_s": "$auto_within_s"
      },
      {
       "kind": "level",
       "entity": "$humidity",
       "above": "$auto_level"
      }
     ]
    },
    {
     "id": "fan.if_rose",
     "kind": "if",
     "condition": {
      "kind": "trigger",
      "triggers": [
       "rise",
       "level"
      ]
     }
    },
    {
     "id": "fan.then",
     "kind": "then",
     "action": {
      "kind": "turn_on",
      "targets": [
       "$fan"
      ]
     },
     "settings": {
      "holds": true
     }
    },
    {
     "id": "fan.rule",
     "kind": "block",
     "block": "fan_rule",
     "settings": {
      "fan": "$fan",
      "humidity": "$humidity",
      "light": "$light",
      "name": "$automation_name",
      "by_hand": "$by_hand",
      "auto_rise_by": "$auto_rise_by",
      "auto_within_s": "$auto_within_s",
      "auto_level": "$auto_level",
      "margin": "$margin",
      "after_s": "$after_s",
      "max_s": "$max_s",
      "handover_by": "$handover_by",
      "handover_within_s": "$handover_within_s",
      "start_event": "$start_event",
      "on_light_back": "$on_light_back"
     },
     "branches": {
      "rise": [
       {
        "id": "fan.rise",
        "kind": "then",
        "action": {
         "kind": "turn_off",
         "targets": [
          "$fan"
         ]
        },
        "settings": {
         "holds": true
        }
       }
      ],
      "by_hand": [
       {
        "id": "fan.by_hand",
        "kind": "then",
        "action": {
         "kind": "turn_off",
         "targets": [
          "$fan"
         ]
        },
        "settings": {
         "holds": true
        }
       }
      ],
      "at_most": [
       {
        "id": "fan.at_most",
        "kind": "then",
        "action": {
         "kind": "turn_off",
         "targets": [
          "$fan"
         ]
        },
        "settings": {
         "holds": true
        }
       }
      ]
     }
    }
   ],
   "steps": [
    {
     "kw": "WHEN",
     "kw_cls": "kw when",
     "parts": [
      {
       "text": "Fan",
       "cls": "chip ph",
       "edit": {
        "id": "fan.when",
        "path": "triggers/0/entity",
        "kind": "entity",
        "role": "fan",
        "blank": "fan"
       }
      },
      {
       "text": "is turned on by hand",
       "cls": "w"
      },
      {
       "text": "· or",
       "cls": "w"
      },
      {
       "text": "Humidity",
       "cls": "chip ph",
       "edit": {
        "id": "fan.when",
        "path": "triggers/1/entity",
        "kind": "entity",
        "role": "humidity",
        "blank": "humidity"
       }
      },
      {
       "text": "rises",
       "cls": "w"
      },
      {
       "text": "Rises by",
       "cls": "chip ph",
       "edit": {
        "id": "fan.when",
        "path": "triggers/1/by",
        "kind": "number",
        "unit": "%",
        "scale": 1,
        "int": true,
        "min": 1,
        "max": 100,
        "blank": "auto_rise_by"
       }
      },
      {
       "text": "within",
       "cls": "w"
      },
      {
       "text": "Within",
       "cls": "chip ph",
       "edit": {
        "id": "fan.when",
        "path": "triggers/1/within_s",
        "kind": "number",
        "unit": "min",
        "scale": 60,
        "blank": "auto_within_s"
       }
      },
      {
       "text": "· or",
       "cls": "w"
      },
      {
       "text": "Humidity",
       "cls": "chip ph",
       "edit": {
        "id": "fan.when",
        "path": "triggers/2/entity",
        "kind": "entity",
        "role": "humidity",
        "blank": "humidity"
       }
      },
      {
       "text": "reaches",
       "cls": "w"
      },
      {
       "text": "Or reaches",
       "cls": "chip ph",
       "edit": {
        "id": "fan.when",
        "path": "triggers/2/above",
        "kind": "number",
        "unit": "%",
        "scale": 1,
        "int": true,
        "min": 1,
        "max": 100,
        "blank": "auto_level"
       }
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "fan.when"
     ],
     "at": ""
    },
    {
     "kw": "THEN",
     "kw_cls": "kw then",
     "parts": [
      {
       "text": "Fan",
       "cls": "chip ph",
       "edit": {
        "id": "fan.then",
        "path": "action/targets",
        "kind": "entities",
        "role": "plug",
        "blank": "fan"
       }
      },
      {
       "text": "on",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "fan.if_rose",
      "fan.then"
     ],
     "at": ""
    },
    {
     "kw": "BLOCK",
     "kw_cls": "kw blk",
     "parts": [
      {
       "text": "Fan off rule",
       "cls": ""
      },
      {
       "text": "— which way did it come on?",
       "cls": "w"
      }
     ],
     "note": "Remembers the humidity from before a rise, and when the light went off, through a restart.",
     "ind": false,
     "ids": [
      "fan.rule"
     ],
     "at": ""
    },
    {
     "kw": "rise",
     "kw_cls": "kw br",
     "parts": [
      {
       "text": "then off at the humidity before",
       "cls": "w"
      },
      {
       "text": "Back to before, plus",
       "cls": "chip ph",
       "edit": {
        "id": "fan.rule",
        "path": "settings/margin",
        "kind": "number",
        "unit": "%",
        "scale": 1,
        "int": true,
        "min": 0,
        "max": null,
        "blank": "margin"
       }
      }
     ],
     "note": "",
     "ind": true,
     "ids": [
      "fan.rise"
     ],
     "at": "fan.rule/rise"
    },
    {
     "kw": "by hand",
     "kw_cls": "kw br",
     "parts": [
      {
       "text": "then off",
       "cls": "w"
      },
      {
       "text": "After the light goes off",
       "cls": "chip ph",
       "edit": {
        "id": "fan.rule",
        "path": "settings/after_s",
        "kind": "number",
        "unit": "min",
        "scale": 60,
        "blank": "after_s"
       }
      },
      {
       "text": "after",
       "cls": "w"
      },
      {
       "text": "The room’s light",
       "cls": "chip ph",
       "edit": {
        "id": "fan.rule",
        "path": "settings/light",
        "kind": "entity",
        "role": "light",
        "blank": "light"
       }
      },
      {
       "text": "goes off",
       "cls": "w"
      },
      {
       "text": "· light never on: after the fan started",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": true,
     "ids": [
      "fan.by_hand"
     ],
     "at": "fan.rule/by_hand"
    },
    {
     "kw": "at most",
     "kw_cls": "kw br",
     "parts": [
      {
       "text": "then off after",
       "cls": "w"
      },
      {
       "text": "At most, whatever the rule",
       "cls": "chip ph",
       "edit": {
        "id": "fan.rule",
        "path": "settings/max_s",
        "kind": "number",
        "unit": "min",
        "scale": 60,
        "blank": "max_s"
       }
      },
      {
       "text": "whatever the rule",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": true,
     "ids": [
      "fan.at_most"
     ],
     "at": "fan.rule/at_most"
    }
   ],
   "labels": {
    "fan": "Fan",
    "humidity": "Humidity",
    "light": "The room’s light",
    "by_hand": "By hand",
    "auto_rise_by": "Rises by",
    "auto_within_s": "Within",
    "auto_level": "Or reaches",
    "margin": "Back to before, plus",
    "after_s": "After the light goes off",
    "max_s": "At most, whatever the rule",
    "handover_by": "Counts as a real rise from",
    "handover_within_s": "Turn off · Within",
    "start_event": "Count down from",
    "on_light_back": "The light on again"
   },
   "model": {
    "id": "fan",
    "name": "Fan",
    "version": 1,
    "from": [
     "fan",
     1
    ],
    "next_id": 1,
    "sections": [
     {
      "key": "devices",
      "title": "Devices",
      "sub": ""
     },
     {
      "key": "turn_on",
      "title": "Turn on",
      "sub": "either way, or both"
     },
     {
      "key": "turn_off",
      "title": "Turn off",
      "sub": "the rule depends on how it came on"
     }
    ],
    "inputs": [
     {
      "key": "fan",
      "kind": "fan",
      "default": null,
      "label": "Fan",
      "help": "",
      "section": "devices",
      "optional": false,
      "placeholder": null,
      "pair": null,
      "least": null,
      "options": [],
      "per_light": false
     },
     {
      "key": "humidity",
      "kind": "sensor",
      "default": null,
      "label": "Humidity",
      "help": "",
      "section": "devices",
      "optional": true,
      "placeholder": null,
      "pair": null,
      "least": null,
      "options": [],
      "per_light": false
     },
     {
      "key": "light",
      "kind": "light",
      "default": null,
      "label": "The room’s light",
      "help": "its going off starts the clear-the-air countdown",
      "section": "devices",
      "optional": false,
      "placeholder": null,
      "pair": null,
      "least": null,
      "options": [],
      "per_light": false
     },
     {
      "key": "by_hand",
      "kind": "on/off",
      "default": true,
      "label": "By hand",
      "help": "The wall switch or the fan itself. Roomwise then only decides when to turn it off.",
      "section": "turn_on",
      "optional": false,
      "placeholder": null,
      "pair": null,
      "least": null,
      "options": [],
      "per_light": false
     },
     {
      "key": "auto_rise_by",
      "kind": "percent",
      "default": 8,
      "label": "Rises by",
      "help": "A bath or shower. The humidity from before the rise is remembered.",
      "section": "turn_on",
      "optional": false,
      "placeholder": null,
      "pair": "auto_within_s",
      "least": null,
      "options": [],
      "per_light": false
     },
     {
      "key": "auto_within_s",
      "kind": "seconds",
      "default": 600,
      "label": "Within",
      "help": "",
      "section": "turn_on",
      "optional": false,
      "placeholder": null,
      "pair": null,
      "least": null,
      "options": [],
      "per_light": false
     },
     {
      "key": "auto_level",
      "kind": "percent",
      "default": 75,
      "label": "Or reaches",
      "help": "Either can be off: set it to 0.",
      "section": "turn_on",
      "optional": false,
      "placeholder": null,
      "pair": null,
      "least": null,
      "options": [],
      "per_light": false
     },
     {
      "key": "margin",
      "kind": "percent",
      "default": 5,
      "label": "Back to before, plus",
      "help": "Off when the humidity is back to where it was before, plus a margin — it never gets quite back.",
      "section": "turn_off",
      "optional": false,
      "placeholder": null,
      "pair": null,
      "least": null,
      "options": [],
      "per_light": false
     },
     {
      "key": "after_s",
      "kind": "seconds",
      "default": 900,
      "label": "After the light goes off",
      "help": "Light never on: counted from when the fan started. Light on again: the countdown waits.",
      "section": "turn_off",
      "optional": false,
      "placeholder": null,
      "pair": null,
      "least": 1,
      "options": [],
      "per_light": false
     },
     {
      "key": "max_s",
      "kind": "seconds",
      "default": 3600,
      "label": "At most, whatever the rule",
      "help": "So a light left on can’t run the fan for ever.",
      "section": "turn_off",
      "optional": false,
      "placeholder": null,
      "pair": null,
      "least": 1,
      "options": [],
      "per_light": false
     },
     {
      "key": "handover_by",
      "kind": "percent",
      "default": null,
      "label": "Counts as a real rise from",
      "help": "That hands over to the humidity rule. Smaller changes, like a person in a small room, are ignored. Same as the automatic-on rise unless changed.",
      "section": "turn_off",
      "optional": true,
      "placeholder": null,
      "pair": "handover_within_s",
      "least": null,
      "options": [],
      "per_light": false
     },
     {
      "key": "handover_within_s",
      "kind": "seconds",
      "default": null,
      "label": "Within",
      "help": "",
      "section": "turn_off",
      "optional": true,
      "placeholder": null,
      "pair": null,
      "least": null,
      "options": [],
      "per_light": false
     },
     {
      "key": "start_event",
      "kind": "trigger",
      "default": null,
      "label": "Count down from",
      "help": "Empty: the light goes off.",
      "section": "turn_off",
      "optional": true,
      "placeholder": null,
      "pair": null,
      "least": null,
      "options": [],
      "per_light": false
     },
     {
      "key": "on_light_back",
      "kind": "choice",
      "default": "cancel",
      "label": "The light on again",
      "help": "",
      "section": "turn_off",
      "optional": false,
      "placeholder": null,
      "pair": null,
      "least": null,
      "options": [
       "cancel",
       "restart"
      ],
      "per_light": false
     }
    ],
    "steps": [
     {
      "id": "fan.when",
      "when": [
       {
        "sensor": "$fan",
        "to": "on",
        "by_hand": true,
        "only_if": "$by_hand"
       },
       {
        "rise": "$humidity",
        "by": "$auto_rise_by",
        "within": "$auto_within_s",
        "only_if": [
         "$humidity",
         "$auto_rise_by"
        ]
       },
       {
        "level": "$humidity",
        "above": "$auto_level",
        "only_if": [
         "$humidity",
         "$auto_level"
        ]
       }
      ]
     },
     {
      "id": "fan.if_rose",
      "if": {
       "trigger": [
        "rise",
        "level"
       ]
      },
      "only_if": [
       "$humidity",
       [
        "$auto_rise_by",
        "$auto_level"
       ]
      ]
     },
     {
      "id": "fan.then",
      "then": {
       "turn_on": "$fan"
      },
      "holds": true,
      "only_if": [
       "$humidity",
       [
        "$auto_rise_by",
        "$auto_level"
       ]
      ]
     },
     {
      "id": "fan.rule",
      "block": "fan_rule",
      "with": {
       "fan": "$fan",
       "humidity": "$humidity",
       "light": "$light",
       "name": "$automation_name",
       "by_hand": "$by_hand",
       "auto_rise_by": "$auto_rise_by",
       "auto_within_s": "$auto_within_s",
       "auto_level": "$auto_level",
       "margin": "$margin",
       "after_s": "$after_s",
       "max_s": "$max_s",
       "handover_by": "$handover_by",
       "handover_within_s": "$handover_within_s",
       "start_event": "$start_event",
       "on_light_back": "$on_light_back"
      },
      "branches": {
       "rise": [
        {
         "id": "fan.rise",
         "then": {
          "turn_off": "$fan"
         },
         "holds": true
        }
       ],
       "by_hand": [
        {
         "id": "fan.by_hand",
         "then": {
          "turn_off": "$fan"
         },
         "holds": true
        }
       ],
       "at_most": [
        {
         "id": "fan.at_most",
         "then": {
          "turn_off": "$fan"
         },
         "holds": true
        }
       ]
      }
     }
    ],
    "makes": {},
    "words": {
     "parts": {
      "turns": "[{.to|is:off}goes off|[{.to|is:on}comes on|changes]]"
     },
     "does": "[{humidity|any}{auto_rise_by|any:auto_level}[{by_hand|is:false}When|By hand, or when] {humidity|chip:sn} [{auto_rise_by|any}rises {auto_rise_by} within {auto_within_s|minutes|chip:num}|reaches {auto_level}] →|Turned on by hand →] {fan|chip:fn} [{humidity|any}{auto_rise_by|any:auto_level}on · off at {margin|plus|chip:num} above before[{by_hand|is:false}|, or {after_s|minutes|chip:num} after [{start_event|not}[{light|not}the fan starts|the light goes off]|[{start_event|items|pluck:entity|same:light}[{light|not}the fan starts|the light {start_event|items|each:turns}]|{start_event}]]]|off {after_s|minutes|chip:num} after [{light|any}{start_event|not}{light|chip:lt} goes off|[{start_event|not}[{light|not}the fan starts|the light goes off]|[{start_event|items|pluck:entity|same:light}[{light|not}the fan starts|the light {start_event|items|each:turns}]|{start_event}]]]] · at most {max_s|minutes|chip:num}",
     "line": "[{humidity|any}{auto_rise_by|any:auto_level}[{by_hand|is:false}Humidity|By hand, or humidity] [{auto_rise_by|any}rises *{auto_rise_by}* in *{auto_within_s|minutes}*|reaches *{auto_level}*] → fan on · off at *{margin|plus}*[{by_hand|is:false}|, or *{after_s|minutes}* after [{start_event|not}[{light|not}the fan starts|the light goes off]|[{start_event|items|pluck:entity|same:light}[{light|not}the fan starts|the light {start_event|items|each:turns}]|{start_event}]]]|By hand → off *{after_s|minutes}* after [{start_event|not}[{light|not}the fan starts|the light goes off]|[{start_event|items|pluck:entity|same:light}[{light|not}the fan starts|the light {start_event|items|each:turns}]|{start_event}]] · at most *{max_s|minutes}*]",
     "tile": "By hand, or when {humidity|ph:humidity} rises {auto_rise_by} within {auto_within_s|minutes|chip:num} → {fan|ph:fan} on · off at {margin|plus|chip:num} above before, or {after_s|minutes|chip:num} after {light|ph:the light} goes off"
    },
    "upgrade": {}
   },
   "words": {
    "parts": {
     "turns": "[{.to|is:off}goes off|[{.to|is:on}comes on|changes]]"
    },
    "does": "[{humidity|any}{auto_rise_by|any:auto_level}[{by_hand|is:false}When|By hand, or when] {humidity|chip:sn} [{auto_rise_by|any}rises {auto_rise_by} within {auto_within_s|minutes|chip:num}|reaches {auto_level}] →|Turned on by hand →] {fan|chip:fn} [{humidity|any}{auto_rise_by|any:auto_level}on · off at {margin|plus|chip:num} above before[{by_hand|is:false}|, or {after_s|minutes|chip:num} after [{start_event|not}[{light|not}the fan starts|the light goes off]|[{start_event|items|pluck:entity|same:light}[{light|not}the fan starts|the light {start_event|items|each:turns}]|{start_event}]]]|off {after_s|minutes|chip:num} after [{light|any}{start_event|not}{light|chip:lt} goes off|[{start_event|not}[{light|not}the fan starts|the light goes off]|[{start_event|items|pluck:entity|same:light}[{light|not}the fan starts|the light {start_event|items|each:turns}]|{start_event}]]]] · at most {max_s|minutes|chip:num}",
    "line": "[{humidity|any}{auto_rise_by|any:auto_level}[{by_hand|is:false}Humidity|By hand, or humidity] [{auto_rise_by|any}rises *{auto_rise_by}* in *{auto_within_s|minutes}*|reaches *{auto_level}*] → fan on · off at *{margin|plus}*[{by_hand|is:false}|, or *{after_s|minutes}* after [{start_event|not}[{light|not}the fan starts|the light goes off]|[{start_event|items|pluck:entity|same:light}[{light|not}the fan starts|the light {start_event|items|each:turns}]|{start_event}]]]|By hand → off *{after_s|minutes}* after [{start_event|not}[{light|not}the fan starts|the light goes off]|[{start_event|items|pluck:entity|same:light}[{light|not}the fan starts|the light {start_event|items|each:turns}]|{start_event}]] · at most *{max_s|minutes}*]",
    "tile": "By hand, or when {humidity|ph:humidity} rises {auto_rise_by} within {auto_within_s|minutes|chip:num} → {fan|ph:fan} on · off at {margin|plus|chip:num} above before, or {after_s|minutes|chip:num} after {light|ph:the light} goes off"
   },
   "preview": [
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
   "preview_of": "Bath fan",
   "used_by": [
    "Bath fan",
    "Toilet fan"
   ],
   "update": null
  }
 },
 "editor": {
  "text": "recipe: staircase\nname: Staircase\ninputs:\n  bottom:     { type: motion sensor, label: Bottom of the stairs }\n  top:        { type: motion sensor, label: Top of the stairs }\n  top_max:    { type: metres, default: 1.5 }\n  lights:     { type: lights }\n  down_for:   { type: minuets, default: 3 }\n\nsteps:\n  - when:\n      - { sensor: $top, within: $to }\n  - if: { period: [evening, night] }\n",
  "line": 12,
  "col": 35,
  "problems": [
   {
    "line": 8,
    "text": "“minuets” isn’t a kind of setting. Did you mean minutes? Kinds: seconds, minutes, metres, percent, lights, motion sensor, …",
    "suggestion": "minutes",
    "severity": "error"
   },
   {
    "line": 11,
    "text": "This step needs an id: — a name no other step has.",
    "suggestion": null,
    "severity": "error"
   },
   {
    "line": 12,
    "text": "There’s no setting “to”. Did you mean top?",
    "suggestion": "top",
    "severity": "error"
   },
   {
    "line": 13,
    "text": "This step needs an id: — a name no other step has.",
    "suggestion": null,
    "severity": "error"
   }
  ],
  "suggestions": [
   {
    "text": "$top_max",
    "detail": "metres · 1.5"
   },
   {
    "text": "$top",
    "detail": "motion sensor"
   },
   {
    "text": "$bottom",
    "detail": "motion sensor"
   },
   {
    "text": "$lights",
    "detail": "lights"
   },
   {
    "text": "$down_for",
    "detail": "minuets · 3"
   }
  ]
 },
 "yaml": {
  "staircase_lights": {
   "text": "recipe: staircase\nform:\n  bottom: binary_sensor.stairs_bottom\n  top: binary_sensor.stairs_top\n  bottom_distance: sensor.stairs_bottom_distance\n  max_m: 2.6\n  top_distance: null\n  top_max_m: 1.5\n  window_s: 30\n  lights:\n    day:\n      regular: []\n      dimmable: []\n    evening:\n      regular: []\n      dimmable:\n      - light.staircase_led\n      - light.fixture_rail_led\n    night:\n      regular: []\n      dimmable:\n      - light.staircase_led\n      - light.fixture_rail_led\n  off_after_s: 10\n  one_end_s: 20\n  down_lights:\n    day:\n      regular: []\n      dimmable: []\n    evening:\n      regular: []\n      dimmable:\n      - light.kitchen_led\n      levels:\n        light.kitchen_led: 60\n    night:\n      regular: []\n      dimmable:\n      - light.kitchen_led\n      levels:\n        light.kitchen_led: 40\n  down_for_s: 180\n  keep_on_while: binary_sensor.entryway\n",
   "steps": "recipe: staircase\nform:\n  bottom: binary_sensor.stairs_bottom\n  top: binary_sensor.stairs_top\n  bottom_distance: sensor.stairs_bottom_distance\n  max_m: 2.6\n  top_distance: null\n  top_max_m: 1.5\n  window_s: 30\n  lights:\n    day:\n      regular: []\n      dimmable: []\n    evening:\n      regular: []\n      dimmable:\n      - light.staircase_led\n      - light.fixture_rail_led\n    night:\n      regular: []\n      dimmable:\n      - light.staircase_led\n      - light.fixture_rail_led\n  off_after_s: 10\n  one_end_s: 20\n  down_lights:\n    day:\n      regular: []\n      dimmable: []\n    evening:\n      regular: []\n      dimmable:\n      - light.kitchen_led\n      levels:\n        light.kitchen_led: 60\n    night:\n      regular: []\n      dimmable:\n      - light.kitchen_led\n      levels:\n        light.kitchen_led: 40\n  down_for_s: 180\n  keep_on_while: binary_sensor.entryway\nsteps:\n- id: stairs.when\n  kind: when\n  triggers:\n  - kind: state\n    entity: binary_sensor.stairs_bottom\n    to: 'on'\n    from: 'off'\n    within_m: 2.6\n    distance: sensor.stairs_bottom_distance\n  - kind: state\n    entity: binary_sensor.stairs_top\n    to: 'on'\n    from: 'off'\n- id: stairs.if\n  kind: if\n  condition:\n    kind: period\n    periods:\n    - evening\n    - night\n- id: stairs.then\n  kind: then\n  action:\n    kind: light_on\n    targets:\n    - light.staircase_led\n    - light.fixture_rail_led\n    brightness:\n      evening: 30\n      night: 10\n  settings:\n    holds: true\n- id: stairs.direction\n  kind: block\n  block: direction\n  settings:\n    a: binary_sensor.stairs_bottom\n    b: binary_sensor.stairs_top\n    a_distance: sensor.stairs_bottom_distance\n    a_max_m: 2.6\n    b_distance: null\n    b_max_m: 1.5\n    window_s: 30\n    did:\n      up:\n        evening: Stairs 30 %\n        night: Stairs 10 %\n      down:\n        evening: Stairs 30 %, {light.kitchen_led} 60 % for 3 min\n        night: Stairs 10 %, {light.kitchen_led} 40 % for 3 min\n      one_end: One end only · stairs lit 20 s\n    say:\n      up:\n        evening:\n          so: Evening, so the stairs and handrail went to 30 % and off 10 s after.\n          light:\n          - Stairs 30 %\n          - off 10 s after\n        night:\n          so: Night, so the stairs and handrail went to 10 % and off 10 s after.\n          light:\n          - Stairs 10 %\n          - off 10 s after\n      down:\n        evening:\n          so: It’s evening, so the stairs and handrail went to 30 % and the {light.kitchen_led} to 60\n            % for 3 min, longer while {binary_sensor.entryway} sees someone.\n          light:\n          - '{light.kitchen_led} 60 %'\n          - for 3 min\n        night:\n          so: It’s night, so the stairs and handrail went to 10 % and the {light.kitchen_led} to 40 %\n            for 3 min, longer while {binary_sensor.entryway} sees someone.\n          light:\n          - '{light.kitchen_led} 40 %'\n          - for 3 min\n      one_end:\n        evening:\n          so: It’s evening, so the stairs go off 20 s later.\n          light:\n          - Stairs 30 %\n          - off 20 s after\n        night:\n          so: It’s night, so the stairs go off 20 s later.\n          light:\n          - Stairs 10 %\n          - off 20 s after\n  branches:\n    up:\n    - id: stairs.up\n      kind: then\n      action:\n        kind: light_off\n        targets:\n        - light.staircase_led\n        - light.fixture_rail_led\n        after_s: 10\n      settings:\n        holds: true\n    down:\n    - id: stairs.down\n      kind: then\n      action:\n        kind: light_on\n        targets:\n        - light.kitchen_led\n        brightness:\n          evening: 60\n          night: 40\n        for_s: 180\n        keep_on_while: binary_sensor.entryway\n      settings:\n        holds: true\n    - id: stairs.down_stairs\n      kind: then\n      action:\n        kind: light_off\n        targets:\n        - light.staircase_led\n        - light.fixture_rail_led\n        after_s: 10\n      settings:\n        holds: true\n    one_end:\n    - id: stairs.one_end\n      kind: then\n      action:\n        kind: light_off\n        targets:\n        - light.staircase_led\n        - light.fixture_rail_led\n        after_s: 20\n      settings:\n        holds: true\n"
  },
  "landing_stairs": {
   "text": "steps:\n- id: stairs.when\n  kind: when\n  triggers:\n  - kind: state\n    entity: binary_sensor.stairs_bottom\n    to: 'on'\n    from: 'off'\n  - kind: state\n    entity: binary_sensor.stairs_top\n    to: 'on'\n    from: 'off'\n- id: stairs.if\n  kind: if\n  condition:\n    kind: period\n    periods:\n    - evening\n    - night\n- id: stairs.then\n  kind: then\n  action:\n    kind: light_on\n    targets:\n    - light.staircase_led\n    - light.fixture_rail_led\n    levels:\n      evening:\n        light.staircase_led: 30\n        light.fixture_rail_led: 30\n      night:\n        light.staircase_led: 10\n        light.fixture_rail_led: 10\n  settings:\n    holds: true\n- id: stairs.direction\n  kind: block\n  block: direction\n  settings:\n    a: binary_sensor.stairs_bottom\n    b: binary_sensor.stairs_top\n    a_distance: null\n    a_max_m: 2.6\n    b_distance: null\n    b_max_m: 1.5\n    window_s: 30\n    did:\n      up:\n        evening: Stairs 30 %\n        night: Stairs 10 %\n      down:\n        evening: Stairs 30 %\n        night: Stairs 10 %\n      one_end: One end only · stairs lit 20 s\n    say:\n      up:\n        evening:\n          so: Evening, so the stairs and handrail went to 30 % and off 10 s after.\n          light:\n          - Stairs 30 %\n          - off 10 s after\n        night:\n          so: Night, so the stairs and handrail went to 10 % and off 10 s after.\n          light:\n          - Stairs 10 %\n          - off 10 s after\n      down:\n        evening:\n          so: It’s evening, so the stairs and handrail went to 30 % and off 10 s after.\n          light:\n          - Stairs 30 %\n          - off 10 s after\n        night:\n          so: It’s night, so the stairs and handrail went to 10 % and off 10 s after.\n          light:\n          - Stairs 10 %\n          - off 10 s after\n      one_end:\n        evening:\n          so: It’s evening, so the stairs go off 20 s later.\n          light:\n          - Stairs 30 %\n          - off 20 s after\n        night:\n          so: It’s night, so the stairs go off 20 s later.\n          light:\n          - Stairs 10 %\n          - off 20 s after\n  branches:\n    up:\n    - id: stairs.up\n      kind: then\n      action:\n        kind: light_off\n        targets:\n        - light.staircase_led\n        - light.fixture_rail_led\n        after_s: 10\n      settings:\n        holds: true\n    down:\n    - id: stairs.down_stairs\n      kind: then\n      action:\n        kind: light_off\n        targets:\n        - light.staircase_led\n        - light.fixture_rail_led\n        after_s: 10\n      settings:\n        holds: true\n    one_end:\n    - id: stairs.one_end\n      kind: then\n      action:\n        kind: light_off\n        targets:\n        - light.staircase_led\n        - light.fixture_rail_led\n        after_s: 20\n      settings:\n        holds: true\n",
   "steps": null
  },
  "dryer_presence": {
   "text": "steps:\n- id: dryer.when\n  kind: when\n  triggers:\n  - kind: state\n    entity: sensor.dryer_plug_energy\n    to: 'on'\n    for_s: 5\n    within_m: 1.5\n- id: dryer.then\n  kind: then\n  action:\n    kind: light_on\n    targets:\n    - light.hallway_led\n",
   "steps": null
  }
 },
 "blocks": {
  "mine": [
   {
    "id": "cycle_states",
    "name": "Appliance cycle (states)",
    "kind": "states",
    "sub": "not used yet",
    "used_by": {
     "recipes": [],
     "blocks": [],
     "automations": []
    },
    "update": true
   },
   {
    "id": "light_for_a_while",
    "name": "Lights for a while",
    "kind": "steps",
    "sub": "used by 1 recipe",
    "used_by": {
     "recipes": [
      "Stair lights"
     ],
     "blocks": [],
     "automations": [
      "Hall light"
     ]
    },
    "update": false
   }
  ],
  "library": [
   {
    "id": "cycle_states",
    "name": "Appliance cycle (states)",
    "kind": "states",
    "sub": "States idle, running and finished · gives started and finished",
    "added": true,
    "copy": null
   },
   {
    "id": "door_chime",
    "name": "Door chime",
    "kind": "states",
    "sub": "States idle and ringing · gives rang",
    "added": false,
    "copy": null
   },
   {
    "id": "light_for_a_while",
    "name": "Lights for a while",
    "kind": "steps",
    "sub": "Built from steps · gives done",
    "added": true,
    "copy": null
   }
  ]
 },
 "block_get": {
  "light_for_a_while": {
   "file": "roomwise/blocks/light_for_a_while.yaml",
   "text": "block: light_for_a_while\nname: Lights for a while\nkind: steps\nversion: 1\ninputs:\n  lights: {type: lights, label: Lights}\n  for_s:  {type: seconds, default: 60, label: Off after}\noutputs: [done]\nsteps:\n  # \"on\" and \"off\" in quotes: alone, YAML reads them as yes and no\n  - {id: \"on\", then: {light_on: $lights}, holds: true}\n  - {id: \"off\", then: {light_off: $lights, after: $for_s}, holds: true}\n  - {id: done, give: done}\nwords:\n  does: \"{lights} on, off after {for_s|minutes}\"\n",
   "problems": [],
   "name": "Lights for a while",
   "kind": "steps",
   "steps": [
    {
     "kw": "THEN",
     "kw_cls": "kw then",
     "parts": [
      {
       "text": "Lights",
       "cls": "chip ph",
       "edit": {
        "id": "on",
        "path": "action/targets",
        "kind": "entities",
        "role": "light",
        "blank": "lights"
       }
      },
      {
       "text": "on",
       "cls": "w"
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "on"
     ],
     "at": ""
    },
    {
     "kw": "THEN",
     "kw_cls": "kw then",
     "parts": [
      {
       "text": "Lights",
       "cls": "chip ph",
       "edit": {
        "id": "off",
        "path": "action/targets",
        "kind": "entities",
        "role": "light",
        "blank": "lights"
       }
      },
      {
       "text": "off",
       "cls": "w"
      },
      {
       "text": "after",
       "cls": "w"
      },
      {
       "text": "Off after",
       "cls": "chip ph",
       "edit": {
        "id": "off",
        "path": "action/after_s",
        "kind": "number",
        "unit": "min",
        "scale": 60,
        "blank": "for_s"
       }
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "off"
     ],
     "at": ""
    },
    {
     "kw": "gives",
     "kw_cls": "kw br",
     "parts": [
      {
       "text": "done",
       "cls": "chip"
      }
     ],
     "note": "",
     "ind": false,
     "ids": [
      "done"
     ],
     "at": ""
    }
   ],
   "labels": {
    "lights": "Lights",
    "for_s": "Off after"
   },
   "sections": [
    {
     "key": "settings",
     "title": "Settings",
     "sub": "",
     "inputs": [
      "lights",
      "for_s"
     ]
    }
   ],
   "inputs": [
    {
     "key": "lights",
     "kind": "lights",
     "default": null,
     "label": "Lights",
     "help": "",
     "section": null,
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "for_s",
     "kind": "seconds",
     "default": 60,
     "label": "Off after",
     "help": "",
     "section": null,
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    }
   ],
   "outputs": [
    "done"
   ],
   "remember": {},
   "start": null,
   "states": [],
   "template_steps": [
    {
     "id": "on",
     "kind": "then",
     "action": {
      "kind": "light_on",
      "targets": [
       "$lights"
      ]
     },
     "settings": {
      "holds": true
     }
    },
    {
     "id": "off",
     "kind": "then",
     "action": {
      "kind": "light_off",
      "targets": [
       "$lights"
      ],
      "after_s": "$for_s"
     },
     "settings": {
      "holds": true
     }
    }
   ],
   "words": {
    "does": "{lights} on, off after {for_s|minutes}"
   },
   "used_by": {
    "recipes": [
     "Stair lights"
    ],
    "blocks": [],
    "automations": [
     "Hall light"
    ]
   },
   "update": null
  },
  "cycle_states": {
   "file": "roomwise/blocks/cycle_states.yaml",
   "text": "block: cycle_states\nname: Appliance cycle (states)\nkind: states\nversion: 1\ninputs:\n  power:        {type: sensor, label: Power}\n  start_w:      {type: watts, default: 10, label: Running above · for, pair: start_min,\n                 help: \"Standby on most plugs is a few watts.\"}\n  start_min:    {type: minutes, default: 2}\n  idle_w:       {type: watts, default: 5, label: Finished below · for, pair: finish_min,\n                 help: \"Long enough that a pause mid-wash doesn’t count.\"}\n  finish_min:   {type: minutes, default: 10}\n  finished_min: {type: minutes, default: 60, label: Shows “finished” for, help: Then back to idle.}\n  lockout_min:  {type: minutes, default: 5, label: Ignore a restart within,\n                 help: \"Opening the door after finishing doesn’t start a new cycle.\"}\noutputs: [started, finished]\nremember: {started_at: null, finished_at: null}\nstart: idle\n# The Appliance block's cycle detector, as states: the same changes at the same moments, without its\n# plug-dropout pause and its resume after a long pause (0.3.2), which a states file can't say.\nstates:\n  idle:\n    on:\n      - {when: {sensor: $power, above: $start_w}, for: $start_min, go: running,\n         set: {started_at: now, finished_at: null}, give: started, say: \"Started: {power} above {start_w} for {start_min}\"}\n  running:\n    on:\n      - {when: {sensor: $power, below: $idle_w}, for: $finish_min, go: finished,\n         set: {finished_at: now}, give: finished, say: \"Finished: {power} below {idle_w} for {finish_min}\"}\n  finished:\n    on:\n      # a restart soon after finishing (the door opened) doesn't count: the lockout\n      - {when: {sensor: $power, above: $start_w}, for: $start_min, if: {memory: finished_at, older_than: $lockout_min},\n         go: running, set: {started_at: now, finished_at: null}, give: started,\n         say: \"Started again: {power} above {start_w} for {start_min}\"}\n    after: {in: $finished_min, go: idle}\nmakes:\n  state: {value: state, domain: sensor, name: \"{automation_name} cycle\", options: [idle, running, finished]}\n",
   "problems": [],
   "name": "Appliance cycle (states)",
   "kind": "states",
   "steps": [],
   "labels": {},
   "sections": [
    {
     "key": "settings",
     "title": "Settings",
     "sub": "",
     "inputs": [
      "power",
      "start_w",
      "start_min",
      "idle_w",
      "finish_min",
      "finished_min",
      "lockout_min"
     ]
    }
   ],
   "inputs": [
    {
     "key": "power",
     "kind": "sensor",
     "default": null,
     "label": "Power",
     "help": "",
     "section": null,
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "start_w",
     "kind": "watts",
     "default": 10,
     "label": "Running above · for",
     "help": "Standby on most plugs is a few watts.",
     "section": null,
     "optional": false,
     "placeholder": null,
     "pair": "start_min",
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "start_min",
     "kind": "minutes",
     "default": 2,
     "label": "",
     "help": "",
     "section": null,
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "idle_w",
     "kind": "watts",
     "default": 5,
     "label": "Finished below · for",
     "help": "Long enough that a pause mid-wash doesn’t count.",
     "section": null,
     "optional": false,
     "placeholder": null,
     "pair": "finish_min",
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "finish_min",
     "kind": "minutes",
     "default": 10,
     "label": "",
     "help": "",
     "section": null,
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "finished_min",
     "kind": "minutes",
     "default": 60,
     "label": "Shows “finished” for",
     "help": "Then back to idle.",
     "section": null,
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    },
    {
     "key": "lockout_min",
     "kind": "minutes",
     "default": 5,
     "label": "Ignore a restart within",
     "help": "Opening the door after finishing doesn’t start a new cycle.",
     "section": null,
     "optional": false,
     "placeholder": null,
     "pair": null,
     "least": null,
     "options": [],
     "per_light": false
    }
   ],
   "outputs": [
    "started",
    "finished"
   ],
   "remember": {
    "started_at": null,
    "finished_at": null
   },
   "start": "idle",
   "states": [
    {
     "name": "idle",
     "line": 22,
     "start": true,
     "ways": [
      {
       "line": 24,
       "when": {
        "sensor": "$power",
        "above": "$start_w"
       },
       "for": "$start_min",
       "if": null,
       "go": "running",
       "give": "started",
       "set": {
        "started_at": "now",
        "finished_at": null
       },
       "do": [],
       "say": "Started: {power} above {start_w} for {start_min}"
      }
     ],
     "after": null
    },
    {
     "name": "running",
     "line": 26,
     "start": false,
     "ways": [
      {
       "line": 28,
       "when": {
        "sensor": "$power",
        "below": "$idle_w"
       },
       "for": "$finish_min",
       "if": null,
       "go": "finished",
       "give": "finished",
       "set": {
        "finished_at": "now"
       },
       "do": [],
       "say": "Finished: {power} below {idle_w} for {finish_min}"
      }
     ],
     "after": null
    },
    {
     "name": "finished",
     "line": 30,
     "start": false,
     "ways": [
      {
       "line": 33,
       "when": {
        "sensor": "$power",
        "above": "$start_w"
       },
       "for": "$start_min",
       "if": {
        "memory": "finished_at",
        "older_than": "$lockout_min"
       },
       "go": "running",
       "give": "started",
       "set": {
        "started_at": "now",
        "finished_at": null
       },
       "do": [],
       "say": "Started again: {power} above {start_w} for {start_min}"
      }
     ],
     "after": {
      "line": 36,
      "when": null,
      "for": "$finished_min",
      "if": null,
      "go": "idle",
      "give": null,
      "set": {},
      "do": [],
      "say": ""
     }
    }
   ],
   "template_steps": [],
   "words": {},
   "used_by": {
    "recipes": [],
    "blocks": [],
    "automations": []
   },
   "update": {
    "block_id": "cycle_states",
    "mine": 1,
    "library": 2,
    "changes": [
     "A new setting: Ignore a restart within, 5 min.",
     "A way out of finished: a restart after the lockout."
    ],
    "diff": "--- cycle_states.yaml (yours)\n+++ cycle_states.yaml (Library)\n@@ -12,3 +12,5 @@\n   finished_min: {type: minutes, default: 60, label: Shows “finished” for}\n+  lockout_min:  {type: minutes, default: 5, label: Ignore a restart within}\n",
    "lost": []
   }
  }
 },
 "block_editor": {
  "text": "block: door_chime\nname: Door chime\nkind: states\ninputs:\n  door: {type: sensor, label: Door}\noutputs: [rang]\nremember: {}\nstart: idle\nstates:\n  idle:\n    on:\n      - {when: {sensor: $door, to: \"on\"}, go: ringing, give: rang}\n  ringing:\n    on:\n      - {when: {sensor: $door, to: \"off\"}, go: runing}\n",
  "line": 16,
  "col": 0,
  "problems": [
   {
    "line": 15,
    "text": "There’s no state “runing”. Did you mean ringing?",
    "suggestion": "ringing",
    "severity": "error"
   }
  ],
  "suggestions": []
 },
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
     "entity_id": "light.fixture_counter_led",
     "name": "Kitchen Sink LED",
     "area": null
    },
    {
     "entity_id": "light.fixture_rail_led",
     "name": "Handrail LED",
     "area": null
    },
    {
     "entity_id": "light.hallway_led",
     "name": "Hallway LED",
     "area": "hallway"
    },
    {
     "entity_id": "light.kitchen_led",
     "name": "Kitchen LED",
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
     "name": "Датчик у коридорі",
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
     "entity_id": "sensor.stairs_bottom_distance",
     "name": "Staircase Down Distance",
     "area": "staircase"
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
     "entity_id": "sensor.dryer_plug_energy",
     "name": "Dryer plug energy",
     "area": null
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
    },
    {
     "entity_id": "sensor.washer_plug_energy",
     "name": "Washing Machine Plug Energy",
     "area": null
    },
    {
     "entity_id": "sensor.washer_plug_power",
     "name": "Washing Machine Plug Power",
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
     "name": "Датчик у коридорі",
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
     "entity_id": "sensor.dryer_plug_energy",
     "name": "Dryer plug energy",
     "area": null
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
    },
    {
     "entity_id": "sensor.washer_plug_energy",
     "name": "Washing Machine Plug Energy",
     "area": null
    },
    {
     "entity_id": "sensor.washer_plug_power",
     "name": "Washing Machine Plug Power",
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
     "entity_id": "sensor.dryer_plug_energy",
     "name": "Dryer plug energy",
     "area": null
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
    },
    {
     "entity_id": "sensor.washer_plug_energy",
     "name": "Washing Machine Plug Energy",
     "area": null
    },
    {
     "entity_id": "sensor.washer_plug_power",
     "name": "Washing Machine Plug Power",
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
     "entity_id": "sensor.dryer_plug_energy",
     "name": "Dryer plug energy",
     "area": null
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
    },
    {
     "entity_id": "sensor.washer_plug_energy",
     "name": "Washing Machine Plug Energy",
     "area": null
    },
    {
     "entity_id": "sensor.washer_plug_power",
     "name": "Washing Machine Plug Power",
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
 "tariff": {
  "tariff": {
   "enabled": true,
   "zones": [
    {
     "name": "Night",
     "price": 4.32,
     "every_day": [
      [
       "23:00",
       "07:00"
      ]
     ],
     "weekdays": [],
     "weekends": [],
     "rest": false,
     "id": "z1"
    },
    {
     "name": "Day",
     "price": 7.2,
     "every_day": [],
     "weekdays": [],
     "weekends": [],
     "rest": true,
     "id": "z2"
    }
   ],
   "meters": [
    "select.washing_machine_monthly",
    "select.drying_machine_monthly"
   ],
   "currency": "UAH",
   "replaces": [
    {
     "kind": "automation",
     "id": "automation.electricity_tariff",
     "name": "Electricity Tariff"
    }
   ],
   "paused_reason": null
  },
  "now": {
   "zone": "Night",
   "price": 4.32,
   "until": "07:00",
   "next": "Day",
   "next_price": 7.2
  },
  "zone_words": [
   "every day 23:00–07:00",
   "every day, the rest of the time"
  ],
  "check": [],
  "now_pct": 4.861111111111111,
  "night": "Night",
  "meter_names": {
   "select.washing_machine_monthly": "Washing Machine Monthly",
   "select.drying_machine_monthly": "Drying Machine Monthly"
  },
  "bars": [
   {
    "zone": "Night",
    "left": 0.0,
    "width": 29.166666666666668
   },
   {
    "zone": "Day",
    "left": 29.166666666666668,
    "width": 66.66666666666666
   },
   {
    "zone": "Night",
    "left": 95.83333333333334,
    "width": 4.166666666666666
   }
  ],
  "problems": [],
  "entities": [
   {
    "key": "zone",
    "name": "Electricity tariff",
    "id": "sensor.electricity_tariff",
    "state": "night"
   },
   {
    "key": "price",
    "name": "Electricity price",
    "id": "sensor.electricity_price",
    "state": "4.32"
   },
   {
    "key": "night",
    "name": "Night tariff",
    "id": "binary_sensor.night_tariff",
    "state": "on"
   }
  ]
 },
 "engine": {
  "paused": false,
  "catch_up_min": 30,
  "gone_after_min": 10,
  "keep_days": 14,
  "notify_targets": [
   "notify.phone",
   "persistent"
  ]
 },
 "made": [
  {
   "name": "Washing machine cycle",
   "by": "Washing machine",
   "id": "sensor.washing_machine_cycle",
   "state": "running",
   "sub": "sensor · House",
   "automation_id": null
  },
  {
   "name": "Washing machine monthly night",
   "by": "Washing machine",
   "id": "sensor.washing_machine_monthly_night",
   "state": "6.8",
   "sub": "sensor · House",
   "automation_id": null
  },
  {
   "name": "Electricity tariff",
   "by": "Roomwise",
   "id": "sensor.electricity_tariff",
   "state": "night",
   "sub": "sensor · House",
   "automation_id": null
  },
  {
   "name": "Electricity price",
   "by": "Roomwise",
   "id": "sensor.electricity_price",
   "state": "4.32",
   "sub": "sensor · House",
   "automation_id": null
  },
  {
   "name": "Boiler plug recovery",
   "by": "Boiler plug",
   "id": "sensor.boiler_plug_recovery",
   "state": "watching",
   "sub": "sensor · Utility",
   "automation_id": null
  },
  {
   "name": "Roomwise problems",
   "by": "Roomwise",
   "id": "binary_sensor.roomwise_problems",
   "state": "off",
   "sub": "binary sensor · House",
   "automation_id": null
  }
 ],
 "unused": [
  {
   "id": "input_boolean.kitchen_led_helper",
   "name": "Kitchen LED helper",
   "why": "the old motion light’s “turned off by hand” memory · Roomwise remembers it now",
   "deletable": true,
   "how": "input_boolean/delete",
   "target_id": "kitchen_led_helper"
  },
  {
   "id": "input_boolean.boiler_recovery_in_progress",
   "name": "Boiler recovery in progress",
   "why": "the old power-cycle automation’s memory",
   "deletable": true,
   "how": "input_boolean/delete",
   "target_id": "boiler_recovery_in_progress"
  },
  {
   "id": "counter.boiler_recovery_attempts",
   "name": "Boiler recovery attempts",
   "why": "the old power-cycle automation’s counter",
   "deletable": true,
   "how": "counter/delete",
   "target_id": "boiler_recovery_attempts"
  },
  {
   "id": "input_number.electricity_price_day",
   "name": "Electricity price day",
   "why": "now a zone price in Settings › Electricity tariff",
   "deletable": true,
   "how": "input_number/delete",
   "target_id": "electricity_price_day"
  }
 ],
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
   "silent_min": 120,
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
  // the Electricity tariff off: Tariff sync is offered again and its automation says nothing
  const off = !!window.PREVIEW?.tariffOff;
  if (off) for (const g of data.areas) for (const c of g.cards) c.replaced = "";
  const answers = {
    "roomwise/automation/get": (m) => ({ ...F.details[m.automation_id], ...(off ? { replaced: "" } : {}), can_import: true }),
    "roomwise/automation/quick": () => ({ ok: true }),
    "roomwise/automation/enable": () => ({ ok: true }),
    "roomwise/automation/disable": () => ({ ok: true }),
    "roomwise/automation/save": () => ({ ok: true }),
    "roomwise/automation/dump": (m) => ({ text: m.steps ? F.yaml[m.automation_id].steps : F.yaml[m.automation_id].text, follows: F.details[m.automation_id].recipe_id }),
    "roomwise/automation/load": (m) => {
      const at = m.text.split("\n").findIndex((l) => /colour:/.test(l));
      return at >= 0 ? { problems: [{ line: at + 1, text: "“colour” is not something a step has. It has: id, kind, triggers, condition, action, block, settings, branches.", suggestion: null, severity: "error" }] }
        : m.dry ? { problems: [] } : { ok: true };
    },
    // asked without its settings, an automation made own before 0.3.3 answers as the server does: the settings it could not read back
    "roomwise/automation/follow": (m) => (m.form || m.automation_id !== "landing_stairs" ? { ok: true }
      : { stored: false, recipe_id: "staircase", form: {}, missing: ["lights"] }),
    "roomwise/automation/delete": () => ({ ok: true, ids: [] }),
    "roomwise/automation/create": (m) => ({ id: String(m.name).toLowerCase().replace(/[^a-z0-9]+/g, "_") }),
    "roomwise/recipes": () => (off ? { tiles: F.recipes_tariff_off, ...F.book_tariff_off } : { tiles: F.recipes, ...F.book }),
    // overlaps: only a range starting at 06:00 meets the Night zone (23:00–07:00), as the server would say
    "roomwise/tariff/check": (m) => ({ overlaps: m.zones.some((z) => (z.every_day || []).some((r) => r[0] === "06:00"))
      ? ["Night and " + m.zones[m.zones.length - 1].name + " both cover 06:00–07:00 on every day. Every minute belongs to one zone."] : [] }),
    "roomwise/recipe/add": (m) => ({ id: m.recipe_id }),
    "roomwise/recipe/remove": (m) => {
      const r = F.book.mine.find((x) => x.id === m.recipe_id);
      return m.confirm ? { ok: true } : { confirm: `Remove ‘${r.name}’ from My recipes? Its file is deleted. A Library recipe can be added again.`, used: r.used_by };
    },
    "roomwise/recipe/get": (m) => F.recipe_get[m.recipe_id] || F.recipe_get.staircase,
    "roomwise/recipe/dump": (m) => { const r = F.recipe_get[m.recipe_id] || F.recipe_get.staircase; return { ...r, model: m.model }; },
    "roomwise/recipe/save": (m) => (m.confirm ? { ok: true } : { confirm: "Save Staircase? 1 automation uses it: Staircase lights. It gets the new setting at its default, 1.5 m, and keeps everything you set before.", count: 1, button: "Save and update 1 automation" }),
    "roomwise/recipe/check": (m) => (m.text === F.editor.text ? { problems: F.editor.problems } : { problems: [] }),
    "roomwise/recipe/complete": (m) => (/\$\w*$/.test(m.text.split("\n")[m.line - 1].slice(0, m.col)) ? { suggestions: F.editor.suggestions } : { suggestions: [] }),
    "roomwise/blocks": () => F.blocks,
    "roomwise/block/get": (m) => F.block_get[m.block_id] || F.block_get.light_for_a_while,
    "roomwise/block/add": (m) => ({ id: m.block_id }),
    "roomwise/block/new": (m) => ({ id: String(m.name).toLowerCase().replace(/[^a-z0-9]+/g, "_") }),
    "roomwise/block/remove": (m) => {
      const r = F.blocks.mine.find((x) => x.id === m.block_id);
      return m.confirm ? { ok: true } : { confirm: `Remove ‘${r.name}’ from My blocks? Its file is deleted. A Library block can be added again.`, used: [], refusal: null };
    },
    "roomwise/block/update": () => ({ ok: true }),
    "roomwise/block/check": (m) => (m.text === F.block_editor.text ? { problems: F.block_editor.problems } : { ...(F.block_get[m.block_id] || {}), text: undefined, problems: [] }),
    "roomwise/block/complete": (m) => (/\$\w*$|go:\s*\w*$/.test(m.text.split("\n")[m.line - 1].slice(0, m.col)) ? { suggestions: F.block_editor.suggestions } : { suggestions: [] }),
    "roomwise/block/save": (m) => (m.confirm ? { ok: true, changed: [], problems: [] } : { confirm: "Save Lights for a while? 1 automation uses it: Hall light. It changes 1 automation: Hall light, through the recipe Stair lights. It keeps its settings.", used: ["Hall light"], count: 1, button: "Save and update 1 automation" }),
    "roomwise/recipe/new": (m) => ({ id: String(m.name).toLowerCase().replace(/[^a-z0-9]+/g, "_") }),
    "roomwise/recipe/update": () => ({ ok: true }),
    "roomwise/import/list": (m) => ({ line: F.import_line, rows: m.show === "all" ? F.import_rows : F.import_rows.filter((r) => r.becomes !== "already") }),
    "roomwise/import/run": (m) => ({ created: m.ids.map((_, i) => "imported_" + i) }),
    "roomwise/candidates": (m) => F.candidates[m.role],
    "roomwise/house/get": () => F.house,
    "roomwise/house/save": () => ({ ok: true }),
    "roomwise/tariff/get": () => F.tariff,
    "roomwise/tariff/save": () => ({ ok: true }),
    "roomwise/tariff/enable": () => ({ ok: true }),
    "roomwise/tariff/disable": () => ({ ok: true }),
    "roomwise/made": () => F.made,
    "roomwise/unused": () => F.unused,
    "roomwise/engine/get": () => ({ engine: F.engine }),
    "roomwise/engine/save": () => ({ ok: true }),
    "roomwise/lights/save": () => ({ ok: true }),
    "roomwise/switch/buttons": (m) => F.buttons[m.device_id],
    "roomwise/activity": (m) => (m.everything ? F.activity.all : F.activity.key),
    // steps/view: the drawn automations' words for rows they have; a new row a dashed stand-in
    "roomwise/steps/view": (m) => {
      const known = Object.values(F.details).flatMap((d) => d.steps || []);
      const KW = { when: ["WHEN", "kw when"], if: ["IF", "kw if"], then: ["THEN", "kw then"], block: ["BLOCK", "kw blk"] };
      const out = [], used = new Set();
      const walk = (rows, at) => rows.forEach((r) => {
        if (used.has(r.id)) return;
        const st = known.find((x) => x.ids.includes(r.id) && x.at === at);
        if (st) { st.ids.forEach((i) => used.add(i)); out.push(st); } else {
          used.add(r.id);
          const [kw, cls] = at ? [at.split("/").pop().replace(/_/g, " "), "kw br"] : KW[r.kind] || [r.kind, "kw if"];
          out.push({ kw, kw_cls: cls, parts: [{ text: (r.block || r.kind).replace(/_/g, " "), cls: "" }, { text: "…", cls: "chip ph" }], note: "", ind: !!at, ids: [r.id], at });
        }
        for (const [o, sub] of Object.entries(r.branches || {})) walk(sub, `${r.id}/${o}`);
      });
      walk(m.rows, "");
      return { steps: out };
    },
  };
  window.PREVIEW_HASS = {
    language: "en", themes: { darkMode: true }, user: { is_admin: true },
    config: { time_zone: "Europe/Kyiv" },
    connection: { addEventListener: () => {}, removeEventListener: () => {}, subscribeMessage: async (cb, msg) => {
      // switch/listen: a press on the wall a moment after the screen opens
      if (msg.type === "roomwise/switch/listen") { window.PREVIEW_CALLS.push(msg); setTimeout(() => cb({ button: "Top right", click: "single", at: "2026-12-10T23:10:00+00:00" }), 300); return () => {}; }
      window.__push = (patch) => cb({ ...data, ...(patch || {}) }); setTimeout(() => cb(data), 0); return () => {}; } },
    states: { "binary_sensor.roomwise_problems": { entity_id: "binary_sensor.roomwise_problems", state: "off", attributes: { count: 0 } } },
    callApi: async (method, path) => { window.PREVIEW_CALLS.push({ method, path }); return {}; },
    callWS: async (msg) => { window.PREVIEW_CALLS.push(msg); const a = answers[msg.type]; return typeof a === "function" ? a(msg) : a ?? {}; },
  };
})();
