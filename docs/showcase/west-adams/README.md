# West Adams showcase: study area

Boundary: **West Adams Neighborhood Council**, City of Los Angeles
(`maps.lacity.org/lahub/rest/services/Boundaries/MapServer/18`, `NC_ID` 75),
fetched 2026-12-10. Chosen on Dr. Quintus Jett's advice in place of the area the
system suggested. Block groups: 2020 TIGERweb, more than half of their own area
inside the boundary.

| | Block groups | km² | People (2020) |
|---|---|---|---|
| Council boundary (used) | 23 | 5.61 | 26,428 |
| System's earlier suggestion | 34 | 7.55 | 42,934 |
| In both | 12 | 3.02 | 13,651 |
| Added (to the west) | 11 | 2.59 | 12,777 |
| Dropped (east and south) | 22 | 4.53 | 29,283 |

`block_groups.json` lists both sets of GEOIDs (`new`, `old34`). The 34 were
recovered by matching count, area and population exactly.

## Showcase run (2026-12-10)

Project `61829c49712a`, all eight steps, every AI draft accepted, knowledgebase on.

- Step 2: 37 factors (25 from the factor sheet, 12 AI-added), all nine level-1 domains covered.
- Map layers: 14,255 buildings, 35 facilities, 37 green spaces, 195 land-use areas,
  1,593 roads, 1,327 sidewalks, 131 transit stops.
- First collection from online: over 30 minutes, mostly retries while the public
  map servers were down or refusing connections.
- Reopened with the network cut off, from a copy holding only the database and the
  project's own folder (27 MB): step 3 gathered everything in 0.7 s, no connection attempted.

Move it to another install with `python -m tools.project_bundle import west-adams-project.zip`.
