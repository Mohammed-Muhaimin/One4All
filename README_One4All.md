# One 4 All

> **One 4 All** is a modular, phone-controlled operating system for
> Raspberry Pi e-paper displays.

## Vision

Create a lightweight platform where the Raspberry Pi acts as a rendering
engine while a browser on a phone acts as the primary user interface.

Goals: - Phone-first - Plugin architecture - Hardware abstraction -
Lightweight enough for Raspberry Pi Zero 2 W - Offline-first - Open
source - Easy to extend

------------------------------------------------------------------------

# Product Requirements Document (PRD)

## Problem

Existing e-paper projects are purpose-built (dashboard, calendar,
picture frame, etc.). They are not designed as extensible platforms.

## Target Users

-   Makers
-   Raspberry Pi enthusiasts
-   Students
-   Developers
-   Home automation users
-   Cybersecurity hobbyists

## Core Features

### Core System

-   Automatic plugin discovery
-   Mobile web UI
-   Authentication (optional)
-   Plugin enable/disable
-   Settings
-   Theme support
-   Logging

### Rendering Engine

-   Text
-   Images
-   Monochrome conversion
-   Partial/full refresh
-   Rotation
-   Sleep mode

### Plugin Manager

-   Detect plugins on startup
-   Hot reload (development)
-   Enable/disable plugins
-   Plugin metadata

### API

REST API plus WebSocket events.

Example endpoints:

    GET /api/plugins
    GET /api/system
    POST /api/display/text
    POST /api/display/image
    POST /api/plugin/{id}/action

### Initial Plugins

-   Text
-   Images (including gifs)
-   Gallery
-   Phone Media Player display with album art
-   QR Generator
-   Drawing
-   Notes

### Future Plugins


-   Games
-   RSS
-   Weather
-   Camera
-   Dashboard
-   Terminal
-   Network Monitor
-   Home Assistant
-   Pwnagotchi Companion

------------------------------------------------------------------------

# Technical Requirements Document (TRD)

## Tech Stack

Backend: - Python 3.12+ - FastAPI - Uvicorn - Pillow - SQLite - Jinja2

Frontend: - HTML - CSS - Vanilla JavaScript

Hardware: - Raspberry Pi Zero 2 W - Waveshare e-paper displays

## Architecture

    Phone Browser
          │
          ▼
     FastAPI Server
          │
     Core Services
     ├── Display Manager
     ├── Plugin Loader
     ├── Storage
     ├── Settings
     ├── Event Bus
     └── API
          │
    Plugins
          │
    Display Driver
          │
    E-paper

## Repository Layout

``` text
one4all/
├── core/
│   ├── api/
│   ├── display/
│   ├── events/
│   ├── plugins/
│   ├── storage/
│   └── auth/
├── plugins/
│   ├── text/
│   ├── images/
│   ├── gallery/
│   ├── qr/
│   └── notes/
├── static/
├── templates/
├── uploads/
├── cache/
├── logs/
├── tests/
├── docs/
├── app.py
└── requirements.txt
```

## Plugin Specification

Every plugin contains:

``` text
plugin_name/
├── manifest.json
├── plugin.py
├── routes.py
├── templates/
├── static/
└── README.md
```

### manifest.json

``` json
{
  "id":"text",
  "name":"Text",
  "version":"1.0.0",
  "author":"Plugin Author",
  "icon":"icon.svg",
  "entry":"plugin.py"
}
```

### Plugin Interface

Each plugin must implement:

-   register(app)
-   get_metadata()
-   render(payload)
-   shutdown()

The core auto-discovers plugins by scanning `/plugins`.

## Core Responsibilities

Display Manager: - Hardware abstraction - Refresh queue - Image
preprocessing

Plugin Loader: - Discovery - Validation - Registration - Lifecycle

Storage: - SQLite - Uploaded images - Settings - Gallery

Event Bus: - Plugin communication - Notifications

## UI Principles

-   Mobile-first
-   Responsive
-   Dark mode
-   Touch-friendly
-   Offline capable

## Security

-   CSRF protection
-   Input validation
-   File upload limits
-   Plugin sandbox where practical
-   Optional authentication

## Performance

-   Boot \< 20 s
-   Display updates \< 1 s (excluding e-paper refresh)
-   RAM target \< 150 MB
-   Idle CPU \< 5%

## Roadmap

### v0.1

Core, plugin loader, text, image.

### v0.2

Gallery, notes, drawing, QR.

### v0.3

WebSockets, dashboard, notifications.

### v0.4

Spotify, games, terminal.

### v1.0

Stable plugin SDK, documentation, multiple display support.

## Success Criteria

-   New plugins require no core modifications.
-   All display interactions occur through the Display Manager.
-   Entire platform manageable from a phone browser.
-   Runs comfortably on Raspberry Pi Zero 2 W with 8 GB storage.
