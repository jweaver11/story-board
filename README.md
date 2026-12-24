# StoryBoard app

StoryBoard is a passion project for authors and illustrators to visualize, organize, and create their novels or comics. 

[Website](https://storyboardstudio.org) | [Download StoryBoard](https://get.flet.app/uQK1nuYs2jy2_I1bU8jIkw)

## Features & Tech
- Google Drive / Cloud collaboration, including creating Google Docs and backing up your story.
- Widget based item creation for Story elements.
- Tab system workspace for all widgets in your story.
- Manuscript Text Editor.
- Create Characters, Worlds, Items, Weapons, etc. using built in templates, or create your own templates.
- Note taking widget with notecards for ideas and research.
- Plotline visualization in Timeline and Node connection formats.
- Connection maps to visualize connections of elements in your story - usually characters.
- Kanban boards for story planning and progress tracking
- Charts for tracking and visualizing power scaling and growth throughout a story's progression.
- Map and location creation with drawing capabilities (coming soon).
- Canvas Boards for sketches and live updates on progress for illustrations (coming soon).
- Folder Organization System.
- Smooth, visually pleasing animations.
- Many color and organization settings.
- Offline editing.

Google Docs open in the embedded web view on supported platforms, or in your browser on Windows and Linux. Deleting a folder moves its Google Docs to the Google Drive trash; folder moves and renames are reflected in Drive on the next story push.

# Gallery
<p align="center">
  <img src="images/Screenshot%206.png" alt="Screenshot 6 of the StoryBoard app" width="700">
  <img src="images/Screenshot%207.png" alt="Screenshot 7 of the StoryBoard app" width="700">
  <img src="images/Screenshot%208.png" alt="Screenshot 8 of the StoryBoard app" width="700">
  <img src="images/Screenshot%209.png" alt="Screenshot 9 of the StoryBoard app" width="700">
  <img src="images/Screenshot%2010.png" alt="Screenshot 10 of the StoryBoard app" width="700">
  <img src="images/Screenshot%2011.png" alt="Screenshot 11 of the StoryBoard app" width="700">
  <img src="images/Screenshot%2018.png" alt="Screenshot 18 of the StoryBoard app" width="700">
  <img src="images/Screenshot%2017.png" alt="Screenshot 17 of the StoryBoard app" width="700">
  <img src="images/Screenshot%2012.png" alt="Screenshot 12 of the StoryBoard app" width="700">
  <img src="images/Screenshot%2013.png" alt="Screenshot 13 of the StoryBoard app" width="700">
  <img src="images/Screenshot%2014.png" alt="Screenshot 14 of the StoryBoard app" width="700">
  <img src="images/Screenshot%2015.png" alt="Screenshot 15 of the StoryBoard app" width="700">
  <img src="images/Screenshot%2016.png" alt="Screenshot 16 of the StoryBoard app" width="700">
</p>

# For Devs

## StoryBoard is built entirely in Python using the Flet framework.

## Run the app

### uv

Run as a desktop app:

```
uv run flet run
```

Run as a web app:

```
uv run flet run --web
```

### Poetry

Install dependencies from `pyproject.toml`:

```
poetry install
```

Run as a desktop app:

```
poetry run flet run
```

Run as a web app:

```
poetry run flet run --web
```

For more details on running the app, refer to the [Getting Started Guide](https://flet.dev/docs/getting-started/).

## Build the app

### Android

```
flet build apk -v
```

For more details on building and signing `.apk` or `.aab`, refer to the [Android Packaging Guide](https://flet.dev/docs/publish/android/).

### iOS

```
flet build ipa -v
```

For more details on building and signing `.ipa`, refer to the [iOS Packaging Guide](https://flet.dev/docs/publish/ios/).

### macOS

```
flet build macos -v
```

For more details on building macOS package, refer to the [macOS Packaging Guide](https://flet.dev/docs/publish/macos/).

### Linux

```
flet build linux -v
```

For more details on building Linux package, refer to the [Linux Packaging Guide](https://flet.dev/docs/publish/linux/).

### Windows

```
flet build windows -v
```

For more details on building Windows package, refer to the [Windows Packaging Guide](https://flet.dev/docs/publish/windows/).
