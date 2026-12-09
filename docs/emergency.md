# Regions for the emergency card

🇬🇧 English · [🇩🇪 Deutsch](emergency.de.md) · [🇵🇱 Polski](emergency.pl.md)

The **emergency card** and the **checklists** of [Breakdown and accident](guide.md#breakdown-and-accident) (an integration you add yourself) know the numbers to call and the steps to take **per region**. A region is **data in the package**, not code: adding your country means adding one object to the package. Nothing in the app has to change.

## Where the regions are

In the package of the integration: the key `"emergency": {"regions": [ ... ]}` of its `plugin.json` ([Integrations](integrations.md)). Each region is one object with an **`id`**. Four come with the official package *Breakdown & accident*:

| `id` | Name | Builds on |
|---|---|---|
| `world` | International (any country) | - (the base every other region builds on) |
| `eu` | Europe (EU) | International |
| `de` | Germany | Europe |
| `pl` | Poland | Europe |

Until somebody chooses a region, a car starts with the region of the **country of the app** (*Settings → System → Region → Country*; Home Assistant knows it, otherwise the language does): *Germany*, *Poland*, and *Europe* for every other country. The choice is made in the settings of the integration (*Region*): *According to the country of the app*, or one region. A region that is added to the package is also added to the choice `region` under `settings` in the same `plugin.json`.

Because the regions are data of the package, a new country arrives with an **update of the package** - without a new version of Car Assistant. The package says in `min_app` which Car Assistant it needs ([Sources](sources.md)).

## What a region looks like

```json
{
  "id": "xx",
  "extends": "eu",
  "name": { "en": "Example country", "de": "Beispielland" },
  "note": { "en": "Guidance for the Example country. It does not replace the instructions of the police.", "de": "..." },
  "numbers": [
    { "id": "police", "number": "123", "label": { "en": "Police", "de": "Polizei" } },
    { "id": "emergency", "number": "112", "label": { "en": "Fire brigade and ambulance" } }
  ],
  "lists": {
    "accident": {
      "title": { "en": "After an accident" },
      "steps": [ { "en": "Stop where it is safe and switch on the hazard lights." } ]
    }
  }
}
```

- **`extends`** names the region this one builds on. What the file names **replaces** what it builds on: a number with the same `id`, a list with the same key. Everything else is taken over. A chain of any length works; a loop is cut.
- **`numbers`** are shown on the card and at the end of every list. A `number` holds digits, a leading plus, spaces and `()-./`; nothing else (a test checks it). Give each an `id` so that a region built on yours can replace it.
- **`lists`**: the keys the app knows are `accident`, `breakdown`, `fire` and `electric` (the last one is shown only for a car that can be charged: write `"only": "electric"` into the list). Another key works too and is shown after these.
- **Texts** are either a plain string or an object with a language per key. **English is the fallback**: write `en` always, and every other language you know. A language that is missing is shown in English.

## Rules for writing the steps

- Short, in the order one does them, one thing per step, in the language of a person who is shaken: *Switch on the hazard lights*, not *The hazard warning system should be activated*.
- Say what a **rule of the country** is only when you are sure and it is stable (a number, a duty to give first aid). Everything else stays general. The page says in its footer that the lists are general guidance, not legal advice; keep to that.
- No names, no brands, no private numbers. A number must be one that anybody in the country can call.

A region is read from the installed package: a changed package (an update) is picked up at once. The official package lives in the [sources repository](https://github.com/Matze89x/ha-car-assistant-sources) (`integrations/emergency`): a new region is added there (a pull request), so that everybody who lives there has it with the next update of the package.
