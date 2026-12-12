# Changelog

All notable changes to ClimCanvas are documented in this file. The format is
based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); entries are
grouped as Added / Changed / Fixed / Removed and written for users of the app
and of the generated scripts. Releases before 1.0 were internal development
versions and are not listed, and changes to the project website (home page,
manual, FAQ, gallery) are not listed either.

## 1.08.1 — 2026-12-12

### Changed

- Public demo: a simpler first screen. The sidebar section is now "Load data", the sample files
  are listed directly (no "Choose from allowed directories" to open first), and the session
  restore block is gone; downloaded sessions open in an installed ClimCanvas.

## 1.08 — 2026-12-10

### Added

- Contour layers: under "Emphasize / hide specific levels", a new choice "Labels on the target
  levels" decides, independently of "Show contour labels", whether the target levels get a
  label: label them even when contour labels are off (for example only the zero line), leave
  them unlabelled even when contour labels are on, or follow the setting (as before).
- Time sections: a range slider for the axis other than time (height / pressure levels,
  latitude or longitude), as vertical sections already had.
- Sections with a date-time axis: "Set time-axis range manually" (under "Axis") sets the two
  ends of the time axis independently of the data cut, so a panel can extend beyond the data
  and leave the missing period blank, for example to give several rows of a long record the
  same width per year. The reproduction script sets the same limits.
- Date-time axes (sections with a time axis, 1-D plots on a time axis): under "Ticks", the
  major tick interval can be set as a unit (year / month / day / hour / minute) times a count,
  with an optional minor tick interval in the same form (on a time axis the "Show minor ticks"
  checkbox is folded into that selector: none / auto / unit × count). Ticks are aligned to the start of the
  unit's cycle (even years, January / April / July / October, 0 / 6 / 12 / 18 h), as the
  automatic ticks are. The label format stays "Time axis format"; without one, the labels
  follow the chosen unit.
- Gridlines can also be drawn at minor ticks ("Gridlines at minor ticks too" under "Ticks"),
  with the same color, width and line style as the major gridlines.

### Fixed

- "Edit all panels" mode: a change that alters the length of a list setting (for example
  removing one entry from manually specified tick positions) is now applied to every panel,
  not only to the one being edited.
- On a logarithmic vertical axis (sections and 1-D plots) tick labels below 1 were printed as
  "0"; they now read 0.1, 0.01 and so on. Labels at or above 1 are unchanged, except that a
  trailing ".0" (as in "10.0") on an axis spanning a single decade is dropped.
- A section filled with "pcolormesh" on a logarithmic pressure axis no longer stretches far
  beyond the top level: the cell edges were linear midpoints between levels, which reach zero
  (or negative pressure) near the top. On a logarithmic axis the cells are now bounded by the
  geometric means of neighbouring levels, so every level sits in the middle of its cell. The
  generated script does the same. Sections without a logarithmic axis are unchanged.

## 1.07.1 — 2026-12-08

### Fixed

- A track layer from a best-track file (RSMC Tokyo, IBTrACS) can again be overlaid on a map whose
  fill or contour comes from a different, gridded file. The pre-render coordinate check demanded
  latitude/longitude coordinates from the track file as well and stopped with "ds1 has no coordinate
  in the lat role"; the same check in `python -m climcanvas validate` / `render` is fixed too.

## 1.07 — 2026-12-07

### Added

- Spanish user interface. "Español" is now a choice in the "言語 / Language" selector at the top of
  the sidebar, and `lang = "es"` in `config.toml` or `CC_LANG=es` starts the app in Spanish. The
  About menu links to the Spanish version of the website.
- Command line `python -m climcanvas` for use without the Streamlit interface: `inspect` prints the
  dimensions, coordinate roles and variables of a netCDF file; `schema` writes the JSON Schema of the
  figure description (`figure_config`); `validate` checks a figure description against the schema
  and the data (unknown keys, wrong types and choices, missing variables, times that are not in
  the file); `render` draws it with the app's renderer; `script` writes the standalone reproduction
  script. Figure descriptions can be passed as a *handoff envelope* (`climcanvas-handoff/1`) that
  carries the paths of the netCDF files, so that scripts and AI agents can prepare a figure for
  the app. The schemas are in `schema/`, one annotated example per plot type in `examples/`.
- Handoff envelopes can be opened in the app. "Restore session" (both the list of saved files
  and the upload) accepts a `*.handoff.json` file and sets the sidebar controls from its
  `figure_config`, so that a figure prepared by a script or an AI agent can be adjusted by hand.
  All plot types are covered (horizontal maps, vertical/time sections, 1-D plots, 1-D
  aggregations, scatter and bubble plots, 2-D aggregations and categorical heatmaps, any number
  of panels) with every layer kind the sidebar offers; items that have no control in the
  sidebar are reported and opened with their defaults, together with the notes written by the
  creator of the file.
- Contour layers accept a single level. "Levels (comma-separated)" of a contour layer now takes
  one value, so a single isoline (the zero line, one isotherm) can be drawn without a dummy
  second level. With colormap line colors no colorbar is drawn when there is only one level.
- Title position. "Text & markers" → "Title" has a new "Title position" (left / center / right;
  default center, as before), reproduced in the generated script. When the time label is shown
  at the same position it replaces the title, and the sidebar warns about it.

## 1.06 — 2026-12-03

### Added

- Track layer: "Select and trim by threshold". Choose a variable (wind, pressure, distance to
  land, latitude, ...) and a threshold; only storms in which the variable reaches the threshold
  (at or above, or at or below) are drawn, each track starts at the first point that reaches it,
  and it ends either at the end of the track or just before the first point that no longer meets
  the condition (optionally with a separate end threshold). Missing values are ignored in the
  test, and the condition is combined with the selection by genesis year/month or index. It is
  listed in the "Processing applied to this figure" box and reproduced in the generated script.
- Track layer: "Pick individual storms from the candidates". After narrowing the tracks by genesis
  year/month, by index or by the threshold condition, a checkbox opens a list of the candidates
  (`index: name (genesis date)`; the name comes from a per-storm text variable such as `name` or
  `sid`, selectable when there are several) from which the storms to draw are chosen.
- Track layer: "Legend (storm names)". Ticking "Show storm names in the legend" labels each track
  line with the storm's name (from a per-storm text variable such as `name`, falling back to `sid`
  and then to `#index`; selectable when there are several), optionally followed by the genesis
  date as `NAME (2026-07-19)`, and lists them in a legend on the map, so the color of each track
  can be read off. The legend's position, coordinates and font size are set in the new "Legend"
  settings of the map mode. A new "Color per track" option draws the tracks with a qualitative
  colormap (tab20 and others, all different up to 20 tracks) instead of the 10-color matplotlib
  cycle. Labels and colors are reproduced in the generated script.
- Legend: when the position is set by coordinates, a new "Anchor" option chooses which corner of
  the legend is placed at (x, y) (default lower left, as before), so a long legend can be put
  outside the frame top-aligned (x = 1.02, y = 1.0 with upper left). Available in every plot mode
  that has a legend.
- Track layer: "Arrow head at the end" puts an arrow head pointing in the direction of motion at the
  last point of the drawn part of each track (after the threshold cut-out and mask-out), in the line's
  color, width and opacity, with an adjustable size. Tracks with a single valid point get none. The
  arrow heads are reproduced in the generated script.

### Fixed

- Opening a file whose latitude and longitude are two-dimensional auxiliary coordinates of
  trajectories (CF `featureType = "trajectory"`, for example IBTrACS) no longer fails with
  `could not convert string to float`. Such data is not treated as a curvilinear grid any more: the
  map mode opens with the track and scatter layers, and the time-section mode is not offered when
  the time coordinate is not a dimension.
- Character (text) variables are left out of the variable lists of every plot mode, since they
  cannot be drawn.
- Best-track files whose longitude and latitude are ordinary variables rather than coordinates
  (for example the RSMC Tokyo best track, or the bundled best-track sample) no longer fail with
  `KeyError: "No variable named None"` when "Set lat/lon extent" is ticked or a polar projection
  is chosen. The extent is now enabled by default with the range of all tracks as its initial
  values, as for other regional data.

### Changed

- In the track layer, longitude and latitude variables that carry a `standard_name` (the merged
  position `lon` / `lat` of IBTrACS) are listed first and selected by default, ahead of the
  per-agency positions.
- The help of "Dimension that separates tracks" in the track layer now names the longitude variable
  and its dimensions (for example `lon(storm, date_time)`) and says which one to choose.

## 1.05.1 — 2026-11-01

### Added

- `lang` in `~/.climcanvas/config.toml` (environment variable `CC_LANG`): the language the
  interface starts in (`ja`, `en`, `zh_CN` or `ko`). The sidebar selector still switches it, and a
  language saved in the startup preset takes precedence.
- Before a file is loaded, the public demo shows an example figure from the gallery of the website.

### Changed

- The public demo starts in English, and the line under the title describes what the app does
  (search engines take their description of the page from the content).

## 1.05 — 2026-10-31

### Added

- A demo mode for a shared public instance (`mode = "demo"` in the configuration file or
  `CC_MODE=demo`): the server-side session save / restore and the startup preset are hidden, a
  banner points to the installation page, and the export resolution and the number of animation
  frames are capped. Combine it with `allowed_dirs` so that only the sample data can be opened.
- A public demo running in this mode: <https://climcanvas.streamlit.app/> (sample data only, no
  installation needed; the entry point is `demo/app.py`).

### Changed

- The hint shown before any file is loaded no longer mentions the sample-data script.

### Fixed

- (affects figure values) `requirements.txt` pins `pyproj<3.8` and `matplotlib<3.11` for pip
  installations: PROJ 9.8 (bundled in pyproj 3.8) shifts coastlines by about 0.19° in latitude
  with cartopy 0.25, and matplotlib 3.11 with cartopy 0.25 gives map axes a non-finite tight
  bounding box, so that the preview and any figure saved with `bbox_inches="tight"` showed only
  the colorbar (see the comments in the file; the conda `environment.yml` was already pinned).
  See `KNOWN_ISSUES.md` KI-2.

## 1.04.2 — 2026-10-26

### Added

- Session save and restore can go down into subdirectories under the `session_dirs` roots with
  📂 buttons ("⬆ Up one level" goes back; the root is the upper limit), the same way as the
  allowed-directory browser for netCDF files. The current location is shown as a "Destination" /
  "Restore from" line with the full path beneath it. "New subdirectory" on the save side creates a
  folder directly under the current location.

### Changed

- The "Destination directory" selector is now labelled "Root" and appears only when `session_dirs`
  lists more than one directory; with a single root the location line is shown instead.

## 1.04.1 — 2026-10-23

### Added

- "Show time" has a "Font size" input for the time label above the plot (default 12 pt, the same
  as the title). The reproduction script carries the size as well.

## 1.04 — 2026-10-21

### Added

- Per-layer fixed time: "Fix the time for this layer" in a layer's settings draws that layer at a
  time chosen from its own file's time axis, independent of the panel time. Fixed layers keep their
  time during time-stepping animations, the reproduction script writes their `.sel(time=...)` with
  that time, and the "Processing applied to this figure" box lists every fixed layer. Useful for a
  climatology from another file under anomalies, or seasonal means from different files side by side.
  A warning is shown when every time-bearing layer of a panel is fixed, since stepping then changes
  only the time label.

### Changed

- When a layer's file lacks the selected time or level (for example after switching a layer to a
  second file whose time axis differs), the error now names the panel, layer, variable, file and
  missing value and shows the file's available range, and points to "Fix the time for this layer",
  instead of xarray's raw "not all values found in index" message.

## 1.03 — 2026-10-21

### Added

- Multiple netCDF files can be opened as one dataset combined along time: type a wildcard pattern in the file path box (for example `hgt/*.nc`), or a list file (`.lst`, one absolute path per line, wildcards allowed) and press "Add". In the allowed-directory browser a button picks all `*.nc` in the current folder, and `.lst` files are listed for selection. The file info shows which files were combined. Files whose grids differ or whose times overlap are rejected instead of being merged silently.
- Reproduction scripts for such datasets use `xr.open_mfdataset` (this needs dask; scripts for a single file are unchanged and still need only xarray, matplotlib and cartopy). A wildcard is written as is with a comment recording how many files matched at generation time; a list file is written out as an explicit list of files.
- Line fill layers (1-D plots): an "Edge" choice for the outline of the filled area — "Default" (matplotlib's default, a thin edge in the fill color, unchanged from before), "none", or "Show" with its own "Edge color" and "Edge width" (drawn opaque; the opacity applies to the fill only). The generated script passes it as `facecolor` / `edgecolor` / `linewidth`.

### Changed

- The README on GitHub now opens with a short animated demo of the GUI (the same recording as the home page of the website).
- The About menu (top-right) now links to the Korean and Chinese versions of the website when the UI language is Korean or Simplified Chinese (previously those languages went to the English version).

### Fixed

- Saving a session to the server (or the local session directory) with a name that already ends in `.json` wrote `name.json.json`, while the lists showed `name.json`. The extension is now stripped from the typed name, the field is labelled as a name, and the file that will be written is shown under it. Sessions saved earlier with the doubled extension still appear and are overwritten as before.
- Korean UI: the hexbin option "fill empty bins" was worded ambiguously (it read as "fill frequency"); the vector-key wording and the "lat/lon" wording are now consistent across labels and help texts.
- Chinese UI: the grid-projection detection message now names the Lambert conformal conic projection the same way as the projection list.

## 1.02.4 — 2026-10-07

### Added

- Histogram layers: the bin width is shown next to "Number of bins" and follows the number of bins and the value range (or the data minimum and maximum when no range is set).
- Histogram layers: "Orientation" (vertical / horizontal; a horizontal histogram puts the values on the y axis and swaps the automatic axis labels) and "Set bar width manually" (the bar width as a fraction of the bin width, for the bar draw style).
- "Plot size": a "Do not fix (follow the figure size)" choice for the axes box aspect ratio, so the plot area stretches with the figure size and the layout margins instead of keeping the fixed default shape (6.4:4.8, or 1:1 for the 2-D plot modes). The default is unchanged, so existing figures keep their shape.

## 1.02.3 — 2026-10-07

### Added

- Line and line-bundle layers (1-D plots, and the line overlaid on 1-D aggregate plots) have a "Marker size (pt)" slider, shown when a marker is chosen; the generated script passes it as `markersize`.

## 1.02.2 — 2026-10-06

### Changed

- The pip requirements and the README now keep cartopy below 0.26 (cartopy 0.26.0 can make polar maps covering all longitudes disappear for some central longitudes; the conda environment file was already pinned to 0.25.0). The pin will be lifted once a cartopy release with the fix is available.

## 1.02.1 — 2026-10-03

### Changed

- The README, the new-issue page on GitHub and "About" in the app menu now link to the English version of the project website; the Japanese site is still linked from each of them, and "About" links to the Japanese site when the UI language is Japanese.
- The English one-line description now reads "atmospheric and oceanic data" instead of "atmospheric and ocean data" (English app subtitle, README).

## 1.02 — 2026-10-03

### Added

- Vertical sections along a path: the "Orientation" of a vertical section can now follow a parallel, a meridian or the great circle between two points, with bilinear interpolation from the surrounding grid points. This works for grids with 1-D longitude/latitude (the great circle is added to the existing longitude–height and latitude–height sections) and for grids with 2-D longitude/latitude (Lambert, polar-stereographic and ocean-model grids, which previously had no vertical section at all), without any knowledge of the map projection of the grid. The number of points is automatic (about one per grid cell) or manual. The interpolation code is embedded in the generated script, which still depends only on numpy, xarray, matplotlib and cartopy.
- For 2-D-coordinate grids, sections along a grid row or column (no interpolation) with the fixed row or column chosen per layer; the sidebar shows the latitude and longitude range of that row or column, since grid rows generally deviate from parallels.
- "Label ticks with longitude and latitude": the x axis ticks of a grid-row/column or great-circle section show the axis value (grid number or distance), the longitude and the latitude on three lines.
- Terrain mask for vertical sections: "Cover the area below the ground with terrain" draws every layer as it is and then fills the area below the ground on top of them, so extrapolated values below mountains are hidden. The ground is taken from a surface pressure variable, from a terrain height variable (height coordinates), or from a height field (e.g. geopotential height) together with the terrain height (the pressure where the height equals the terrain height, interpolated in log p); units are converted from the variables' units attributes (Pa/hPa, m/km, geopotential). The surface variables can come from another loaded file. Contour labels below the ground are hidden as well; the automatic color range still includes the values below the ground, which the box "Processing applied to this figure" points out.
- Section paths on maps: in a multi-panel figure, a map panel can draw the path of a vertical section panel as a line ("Section paths" under the map settings), with optional labels (any text) at the start and end points. The path is taken from the section panel each time the figure is drawn, so it follows changes of the section. All section kinds are supported (longitude–height and latitude–height sections at a fixed latitude/longitude, grid-row/column sections, and sections along a parallel, a meridian or a great circle).
- Coordinate files: a second or later file without longitude/latitude offers a checkbox "Use the same coordinate files as ds0", which attaches the coordinate files of the first file with one click (they are never attached automatically).
- Sample terrain files (terrain height and surface pressure) for the regular and the 2-D-coordinate sample grids are generated by the sample scripts.
- The box "Processing applied to this figure" reports sections along a path (kind, number of points, spacing and grid spacing), sections along a grid line (the fixed row or column and its latitude/longitude range), and that vector/streamline components in great-circle and grid-line sections are drawn as chosen, without projection onto the section.

### Changed

- Robinson and Equal Earth maps: when a longitude/latitude range is given, the central longitude now follows the midpoint of the longitude range ("Match the central longitude to the range midpoint", on by default; untick it to set the central longitude by hand). Sessions saved before this change keep their central longitude: the option is restored as off for them.

## 1.01 — 2026-09-29

### Added

- Hatch layers (maps and sections): "Hatch line color" sets the color of the hatch lines (black by default).
- The new-issue page on GitHub now links to the user manual and FAQ (in Japanese) first, so common questions can be answered before opening an issue.
- The box "Processing applied to this figure" now also notes when error bars are drawn without the layer's value transform (and when an error variable's units attribute differs from the plotted variable's), and when quantities whose units attribute or value transform differ share the same value axis of a 1-D plot (left axis, secondary axis and horizontal-bar axis are checked separately). Units are compared as text, so different spellings of the same unit are also reported as "may differ".
- Sample custom colormaps in `data/sample/cmaps/` (one file per format: `.rgb`, `.txt`, `.dat`). Copy them to `~/.climcanvas/cmaps/` to try the "Custom" colormap group.

### Fixed

- The startup preset now saves the image background (white / color / transparent) and the background color. It still referred to the checkbox that the three-way background choice had replaced, so the background was silently left out of presets.
- Common edit mode ("🔗 All panels shared"): changing the plot mode of the representative panel overwrote the titles, texts, markers and panel labels of the other panels (in every plot mode) with those of the representative panel. Each panel now keeps its own per-mode titles, texts, markers and panel labels, as when a single panel changes its mode.
- (affects figure values) Error bars no longer receive the value transform of the layer. Bar charts applied scale and offset to error amounts taken from a variable, and scatter and bubble charts applied the scale; error amounts (variable or constant) are now drawn as given, in the units shown in the figure. See `KNOWN_ISSUES.md` KI-1.
- Reversing a custom colormap ("reverse colormap" with a colormap from `~/.climcanvas/cmaps/`) failed with "'name_r' is not a valid value for cmap", both in the app and in the generated script. The reversed colormap is now registered alongside the original.

### Changed

- Server scripts: the connection instructions printed by `climcanvas-ports assign` now follow the order in which the user connects — SSH tunnel from their own machine first (`ssh -L 8501:localhost:<assigned port> …`; 8501 is any free port on their machine), then the launcher on the server, then the browser at `http://localhost:8501`. The launcher prints the same tunnel command.
- The reproduction script for animations now follows "netCDF path style" (absolute / relative) like the script for still figures; it always wrote absolute paths before.
- The README states which versions have a Zenodo version DOI (milestone versions only); other versions are cited with the concept DOI and the version number.
- The help text of the session download button no longer says the file name is fixed; any name can be used when saving or restoring.
- The session restore and overwrite pickers in the sidebar now abbreviate long directory paths and file names in the middle (home directory as `~`) and show the full selected name underneath, so long names stay readable in the narrow sidebar.

## 1.00.1 — 2026-09-28

### Added

- Links to the project website (in Japanese, with the user manual and FAQ) from the README, the issue forms, `CITATION.cff` and the "About" menu.

### Changed

- `CITATION.cff` and the README now carry the Zenodo concept DOI (10.5281/zenodo.22997360). Every release is archived on Zenodo with its own version DOI.

### Fixed

- "About" in the app menu now opens the bug report and feature request forms directly, with the version filled in; the form chooser page did not carry the version over. The version placeholder in the forms was updated.

## 1.00 — 2026-09-27

First public release. The entries below list the changes since the last
internal version (0.98).

### Added

- GitHub issue forms for bug reports and feature requests. The new-issue page also links to a feedback form (English and Japanese) for comments and requests from users without a GitHub account.
- "About" in the app menu (top right) shows the version and links to the feedback form (in the UI language, with the version filled in), GitHub Issues and the license. The links only open a web page; the app sends nothing. Requires Streamlit 1.46 or later; with older versions the menu item is not shown.
- A box under the figure, "Processing applied to this figure", lists per panel the value transforms (scale a and offset b for each variable, with the variable's units attribute), the range averages (dimension, range, arithmetic or cos(lat)-weighted, number of grid points, and the number of missing values excluded from the mean), maskout thresholds, and a reminder that vector components on curvilinear grids are not rotated. It appears only when such processing is applied.
- `config.example.toml`: a commented template of the optional user configuration (`allowed_dirs`, `session_dirs`, `mode`) to copy to `~/.climcanvas/config.toml`.
- Curvilinear grids: data whose longitude and latitude are two-dimensional
  arrays (ocean models, WRF, regional models on Lambert conformal grids such
  as ClimCORE) can now be drawn on horizontal maps with every map layer type
  (fill, hatch, contour, vector, streamline, map scatter) in any projection.
  A longitude/latitude range cuts the grid to the bounding box of the points
  inside it; with no range specified, the map extent is the projected
  bounding box of all grid points, so a Lambert grid drawn in its own
  projection fills the frame without margins. Longitudes crossing the
  dateline are handled. Sections along longitude/latitude and
  longitude/latitude range means are not available for these grids, and
  vector components are taken as eastward/northward.
- Coordinate files: when a data file has no longitude/latitude of its own
  (e.g. ClimCORE, whose coordinates live in separate FLON/FLAT files), attach
  them from one or two separate files via "Coordinate file" under each loaded
  file in the sidebar. The choice is saved with the session, and the generated
  script opens and attaches the same files.
- Grid projection detection: for two-dimensional coordinates on a Lambert
  conformal conic (or polar stereographic) grid, the projection, its standard
  parallels and central longitude are inferred from the coordinates and used
  as the initial projection settings, with a note under the projection
  selector.
- New "Line bundle" layer for 1-D plots: draw every slice along one dimension
  (e.g. all ensemble members) with the same color, line style and opacity and a
  single legend entry, instead of one layer per line. Summary lines (mean,
  median, min/max, a percentile, a percentile range or mean ± k sample
  standard deviations) can be overlaid, each with its own color, width, style and legend
  label; the two-line ranges can also be drawn as a shaded band, with or
  without edge lines, and a line width of 0 hides the member lines so that only
  the band is shown.
  Generated scripts reproduce the bundle with a plain loop and numpy nan-aware
  statistics.
- Map settings: a "Geographic data resolution" selector chooses the Natural
  Earth scale (auto / 1:110m / 1:50m / 1:10m) used for coastlines, country
  borders and the land/ocean fill. The default "auto" keeps cartopy's
  extent-based choice, so existing figures are unchanged. Generated scripts
  pass the chosen scale explicitly (`with_scale` / `resolution=`).
- Map settings: "Draw above data" under "Fill land" draws the land fill on top
  of the fill, hatching and vector layers, hiding values that spill onto land,
  while contours, streamlines, tracks, coastlines, borders, gridlines, boxes
  and annotations stay on top of the land. Scatter points, track points and
  the reference vector are also kept above the land. Off by default; generated
  scripts reproduce the same drawing order.
- `KNOWN_ISSUES.md`: a list of bugs that affected figure values (with the
  affected versions and features) and the policy for keeping it current, and
  `CITATION.cff` with the citation metadata that GitHub and Zenodo read.
- README: a Notes section on the warranty disclaimer, network access (Natural
  Earth downloads) and how to opt out of Streamlit's usage statistics.

### Changed

- README: the installation section now explains that a plain clone is always
  the latest release, how to clone a specific version by tag, and how to update.
- Comments in the environment and tooling files (`environment.yml`, `requirements.txt`,
  `ruff.toml`, `pytest.ini`, `.streamlit/config.toml`, the GitHub workflow) are now in English.
- The one-line description now reads "atmospheric and ocean data" (app subtitle in all four
  UI languages, README) instead of "meteorological and climate data".
- The "Install the official Streamlit skills" prompt that Streamlit 1.64+ shows on local
  startup is suppressed: ClimCanvas records the same "Don't show again" marker that the
  prompt's button would write (set `CLIMCANVAS_SKILLS_NUDGE=show` to keep it).
- Horizontal maps: for regional data (not covering the globe) the
  longitude/latitude range is now enabled by default in every projection,
  with the data's extent as the initial values (the longitude range is the
  smallest arc containing all points, so grids crossing the dateline work).
  Global data keeps the previous defaults.
- The layer reorder buttons now explain how stacking works on maps: fills,
  hatching, vectors and scatter always stay below contours, streamlines and
  tracks, so the order only affects layers of the same kind and the legend.
- The "Delete" button next to each loaded file and the "Duplicate" / "Delete"
  buttons in the panel list are now icon buttons with tooltips. Streamlit 1.64
  stopped wrapping button labels, so the text labels were being cut off in the
  narrow sidebar columns.

### Fixed

- Animations now advance every panel, including panels whose layer pins the
  time coordinate to a fixed value; such a panel used to stay on one time step
  in the app while the generated animation script advanced it.
- The "layer type to add" selector now shows its options in the selected UI
  language after switching languages.
- The plot-axis range slider of 1-D plots now spans the coordinate values of
  every loaded file, not just the first one, so a historical run followed by a
  scenario file can be ranged and the min/max inputs stay linked to the slider.
- The move-left / move-right buttons in the panel list no longer overlap each
  other when the sidebar has its default width.
