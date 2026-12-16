![Car Assistant](https://raw.githubusercontent.com/Matze89x/ha-car-assistant/main/docs/banner.png)

# Car Assistant Developer

**The newest development state of Car Assistant - for testing.** Built from the `dev` branch of the same repository. It can hold features that are not finished yet.

## What you should know

- **Experimental.** Home Assistant marks it that way on purpose: this is the newest, least tested state. For everyday use take the **Car Assistant** app.
- **Own app, own data.** It runs next to Car Assistant with its own data folder. Nothing of your real data is touched or shared, and its sensors in Home Assistant carry their own names (`carassistant_dev ...`).
- **Own port.** If you open a network port for it, do not use the one of Car Assistant.
- **The version** looks like `0.8.11.3`: the first three numbers are the release that comes next, the last number counts the development steps on the way. When that release is out, it appears as the normal **Car Assistant** with the three-number version.

## Try it

- Start with a demo car: pick one when you add your first car, or
- restore a backup of one car into it - *Settings → Car → Back up & manage*; the other way round works as well.

## Help us find what is wrong

Please report what you find - a short description and, if you can, a screenshot: https://github.com/Matze89x/ha-car-assistant/issues
