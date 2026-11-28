<h1 align="center">Hexlah</h1>

<p align="center"><em>Malaysia rolled a strategy map. DOSM brought the stats.</em></p>

<p align="center">
  <a href="https://dewpoint-analytics.github.io/hexlah/"><strong>Open the atlas ↗</strong></a> ·
  <a href="#watch-the-trailer">Trailer</a> ·
  <a href="#explore-the-map">Explore the map</a> ·
  <a href="#how-the-atlas-is-built">Behind the build</a>
</p>

<a href="https://dewpoint-analytics.github.io/hexlah/"><img src="assets/atlas-preview.png" alt="Hexlah showing Peninsular Malaysia and Malaysian Borneo as a hex strategy map. Click to open the atlas."></a>

<p align="center"><sub>Click the map to open the live atlas.</sub></p>

**What if you could explore Malaysia’s economy like a strategy map?** Hexlah brings that idea to life using Andrej Karpathy’s original [USACiv renderer](https://karpathy.ai/usaciv/) and real data from the Department of Statistics Malaysia (DOSM). Pan from Peninsular Malaysia to Sabah and Sarawak, hover any hex to see its district, and switch lenses to watch the country change colour, from household income and poverty to population density and the economy.

**1,284 Malaysian hexes · 10 km tile radius · 160 districts · 13 states and 3 federal territories · 23 data lenses · 14 seaports**

## Watch the trailer

<a href="https://dewpoint-analytics.github.io/hexlah/?trailer"><img src="assets/trailer-preview.gif" width="640" alt="Trailer preview: Sabah seen through the poverty, inequality, non-citizen and growth lenses, with district popups."></a>

A 68-second fly-through, recorded straight from the atlas. It zooms in on Mount Kinabalu, opens Sabah's state panel, then tours all 23 lenses, the seaports and Langkawi with real figures: poverty and inequality across Sabah, Bintulu's gold per person, piped water in Sarawak, income and density in the Klang Valley, Port Klang's cargo, and more. **[▶ Watch the trailer in the atlas](https://dewpoint-analytics.github.io/hexlah/?trailer)**: it plays over the live map, and closing it drops you straight into Hexlah.

## Explore the map

Each link opens the atlas at that view.

| Try this | What you’ll see |
| --- | --- |
| [**Household income**](https://dewpoint-analytics.github.io/hexlah/#lens=income) | Median monthly household income for every district. Hulu Langat is the highest at RM 11,404; Bukit Mabong in Sarawak is the lowest at RM 2,589 (HIES 2024). |
| [**Poverty in Sabah**](https://dewpoint-analytics.github.io/hexlah/#lens=poverty&at=2190,330,1.4) | Half of all households in Pitas live below the poverty line. Hover a hex to see its district. |
| [**Gold per person**](https://dewpoint-analytics.github.io/hexlah/#lens=gold_pc) | In the atlas, GDP is called **Gold**. Bintulu’s LNG industry makes it the richest district per head. |
| [**Density in Kuala Lumpur**](https://dewpoint-analytics.github.io/hexlah/#lens=density&at=522,594,3) | About 8,500 residents per km², the most crowded hexes in the country. |
| [**Ports**](https://dewpoint-analytics.github.io/hexlah/#at=470,610,2.3) | Harbour medallions mark all 14 port authorities, sized by cargo. Hover Port Klang: 249 million tonnes and 14.6 million TEU in 2024. Press **R** to hide them. |
| [**Non-citizens**](https://dewpoint-analytics.github.io/hexlah/#lens=noncitizens) | In Kinabatangan, 73% of residents are not Malaysian citizens. |
| [**Durian**](https://dewpoint-analytics.github.io/hexlah/#lens=durian&at=560,500,1.4) | Raub, home of Musang King, harvested 103,000 tonnes of durian in 2024, the most of any district. |
| [**Sabah**](https://dewpoint-analytics.github.io/hexlah/#state=12) | Its population, real GDP, growth, and GDP rank among the 16 regions. |
| [**Putrajaya**](https://dewpoint-analytics.github.io/hexlah/#city=1159149883&at=520,618,3) | The federal territory, small enough to fit in a single hex. |

Drag to pan, scroll to zoom, and use the minimap to jump across the country. Press **/** to search or **L** to cycle lenses.

### The 23 lenses

| Group | Lenses |
| --- | --- |
| People | Density · Population growth (2020–2025) · Under 15 · Aged 65+ · Non-citizens |
| Prosperity | Household income · Poverty · Inequality (Gini) |
| Work | Unemployment · Labour force participation |
| Economy | Gold per person · Manufacturing · Agriculture · Mining · Services |
| Living | Piped water |
| Food | Coconut · Durian · Tea · Pineapple (tonnes harvested per km², 2024) |
| States | State population · State GDP · State GDP growth |

**Ports.** Harbour markers show every port authority in the Ministry of Transport's 2024 cargo table, from Port Klang and Tanjung Pelepas to Teluk Ewa on Langkawi. Hover one for its freight tonnes and container volume. A tourist-destination marker on Langkawi shows its 2.81 million visitor arrivals in 2023 (LADA).

## From tea hills to mountain clouds

Every photo is a door: click one to fly there in the atlas.

### City of lights

<table>
<tr>
<td align="center" valign="top" width="33%"><a href="https://dewpoint-analytics.github.io/hexlah/#lens=density&at=522,594,3"><img width="290" alt="Kuala Lumpur skyline at dusk with the Petronas Twin Towers lit up" src="assets/photos/kl-skyline.jpg"></a><br><strong>Kuala Lumpur at dusk</strong><br><em>“Every lit window is a line in the ledger; together they read RM 265 billion.”</em><br><sub>opens Density: about 8,500 people per km²</sub></td>
<td align="center" valign="top" width="33%"><a href="https://dewpoint-analytics.github.io/hexlah/#lens=gold_pc&city=1159151317&at=522,594,2.8"><img width="290" alt="Petronas Twin Towers seen from directly above, with KLCC Park below" src="assets/photos/petronas-aerial.jpg"></a><br><strong>Petronas Twin Towers</strong><br><em>“Seen from above, ambition is just geometry with a view.”</em><br><sub>opens Gold per person over the capital</sub></td>
<td align="center" valign="top" width="33%"><a href="https://dewpoint-analytics.github.io/hexlah/#city=1159149883&at=520,618,3"><img width="290" alt="Pink-domed Putra Mosque beside Putrajaya Lake" src="https://upload.wikimedia.org/wikipedia/commons/1/11/Putrajaya_-_Putra_Mosque.jpg"></a><br><strong>Putra Mosque, Putrajaya</strong><br><em>“A capital built for government, mirrored in a lake it made for itself.”</em><br><sub>flies to Putrajaya, small enough for one hex</sub></td>
</tr>
</table>

### Wild Malaysia

<table>
<tr>
<td align="center" valign="top" width="33%"><a href="https://dewpoint-analytics.github.io/hexlah/#at=2165,275,3"><img width="290" alt="Clouds below a viewpoint on Mount Kinabalu in Sabah" src="https://thumb.wikimedia.org/wikipedia/commons/thumb/a/a5/Above_the_clouds_on_Mt_Kinabalu.jpg/960px-Above_the_clouds_on_Mt_Kinabalu.jpg"></a><br><strong>Mount Kinabalu, Sabah</strong><br><em>“Mountains keep their records in stone; we only borrowed the elevation.”</em><br><sub>flies to the snow-capped hexes of Sabah</sub></td>
<td align="center" valign="top" width="33%"><a href="https://dewpoint-analytics.github.io/hexlah/#at=1425,755,2.6"><img width="290" alt="A Rafflesia flower in bloom on the rainforest floor" src="assets/photos/rafflesia-sarawak.jpg"></a><br><strong>Rafflesia, Sarawak</strong><br><em>“The rainforest’s rarest bloom: here for days, remembered for a lifetime.”</em><br><sub>flies to Gunung Gading, Sarawak’s Rafflesia park</sub></td>
<td align="center" valign="top" width="33%"><a href="https://dewpoint-analytics.github.io/hexlah/#at=2052,507,2.6"><img width="290" alt="Layered mountain ranges viewed from Mount Murud in Sarawak" src="https://thumb.wikimedia.org/wikipedia/commons/thumb/c/c7/View_of_mountain_ranges_from_the_summit_of_Mount_Murud.jpg/960px-View_of_mountain_ranges_from_the_summit_of_Mount_Murud.jpg"></a><br><strong>Mount Murud, Sarawak</strong><br><em>“On Sarawak’s roof, every border dissolves into cloud.”</em><br><sub>flies to the Borneo highlands</sub></td>
</tr>
</table>

### Highlands and islands

<table>
<tr>
<td align="center" valign="top" width="33%"><a href="https://dewpoint-analytics.github.io/hexlah/#lens=tea&at=486,440,2.2"><img width="290" alt="Green BOH tea plantations across the Cameron Highlands in Pahang" src="https://thumb.wikimedia.org/wikipedia/commons/thumb/1/1f/BOH_tea_plantations%2C_Cameron_Highlands%2C_Pahang%2C_Malaysia.jpg/960px-BOH_tea_plantations%2C_Cameron_Highlands%2C_Pahang%2C_Malaysia.jpg"></a><br><strong>Cameron Highlands, Pahang</strong><br><em>“Ninety-five percent of a nation’s tea, grown in the mist.”</em><br><sub>opens the Tea lens</sub></td>
<td align="center" valign="top" width="33%"><a href="https://dewpoint-analytics.github.io/hexlah/#lens=services&at=310,232,2.8"><img width="290" alt="The curved Langkawi Sky Bridge above the rainforest and the Andaman Sea" src="assets/photos/langkawi-skybridge.jpg"></a><br><strong>Sky Bridge, Langkawi</strong><br><em>“2.8 million visitors a year, and the horizon still has room for one more.”</em><br><sub>opens Services: 80% of Langkawi’s output · hover the island for visitors</sub></td>
</tr>
</table>

### The table

<table>
<tr>
<td align="center" valign="top" width="33%"><a href="https://dewpoint-analytics.github.io/hexlah/#lens=agriculture&at=577,321,1.6"><img width="290" alt="A vendor among baskets of chillies, cucumbers, mushrooms and greens at a Malaysian wet market" src="assets/photos/market.jpg"></a><br><strong>The wet market</strong><br><em>“A market is an economy you can smell: every basket a district’s harvest.”</em><br><sub>opens Agriculture over the east coast</sub></td>
<td align="center" valign="top" width="33%"><a href="https://dewpoint-analytics.github.io/hexlah/#lens=coconut&at=480,600,1.4"><img width="290" alt="A rattan tray of colourful Malay kuih: onde-onde, kuih dadar, kuih lapis and seri muka" src="assets/photos/kuih.jpg"></a><br><strong>Kuih</strong><br><em>“Coconut, pandan, rice flour: three crops, a hundred colours.”</em><br><sub>opens the Coconut lens</sub></td>
<td align="center" valign="top" width="33%"><a href="https://dewpoint-analytics.github.io/hexlah/#lens=coconut&at=455,530,1.9"><img width="290" alt="A Malaysian spread: nasi lemak, nasi kunyit, laksa, curry mee and more" src="assets/photos/nasi-lemak.jpg"></a><br><strong>Nasi lemak and friends</strong><br><em>“Read the table and you read the land: rice, coconut, chilli and sea.”</em><br><sub>opens Coconut, the santan that makes it <i>lemak</i></sub></td>
</tr>
</table>

## How the atlas is built

1. **Join the statistics.** Python loads the DOSM CSVs into SQLite. SQL joins state GDP and population and calculates growth.
2. **Build the hex grid.** The pipeline projects boundaries into a Lambert cylindrical equal-area coordinate system. Land tiles are assigned to states by polygon overlap, with a maximum-overlap rule so that small regions still get a tile.
3. **Add the districts.** Each hex is overlaid on the 160 district boundaries. A hex that straddles districts blends their figures, weighted by the residents each district contributes to it. Density spreads each district's people evenly over its land.
4. **Place the ports.** Each port in `inputs/mot_ports_2024.csv` goes on the nearest hex of its state and is written to `resources.json`, which the renderer draws as markers.
5. **Render in the browser.** The build writes JSON into `docs/data/`. Karpathy’s Canvas renderer reads those files and powers the map, minimap, search, tooltips, and lenses.

The headline GDP sums the 16 regions and excludes DOSM’s geographically unallocated **Supra** GDP. City banners use Natural Earth label estimates (POP_MAX).

**Data notes.** Six newer districts are not yet on the boundary map, so each is folded into the district it was carved from: Membakut into Beaufort, Gedong and Sebuyau into Simunjan, Lingga and Pantu into Sri Aman, and Siburan into Serian. Because Membakut took land from both Beaufort and Papar, their population growth is shown pooled. Perlis and the federal territories take their 2024 income and poverty figures from DOSM’s state tables. Their 2024 inequality and labour figures are not in the district tables, so those hexes show no data on those lenses. District GDP is the 2020 release, the latest published at district level.

Advisors, the Explorer, the City View, airports, and roads are future work. Malaysia publishes no state-to-state freight flow table like the US one behind Karpathy's trade routes, so the ports stand in for trade.

| Path | Role |
| --- | --- |
| `build.py` | Projects boundaries, assigns hexes, and builds JSON |
| `districts.py` | Assigns hexes to districts and builds the district lenses |
| `geography.py` | Elevation, rivers, and populated places |
| `inputs/tourism.csv` | Official visitor arrivals for tourist destinations (Langkawi, from LADA) |
| `inputs/mot_ports_2024.csv` | 2024 cargo and container throughput for the 14 port authorities, with terminal locations |
| `metrics.sql` | Joins the DOSM state datasets and computes regional measures |
| `inputs/` | Source CSVs, boundary files, and elevation tiles |
| `docs/` | Deployable site with HTML, CSS, JavaScript, and data |
| `LICENSE` | All rights reserved for DewPoint Analytics work; the original USACiv renderer stays MIT |

## Run, rebuild, or publish

Preview the prebuilt atlas from the repository root:

```bash
python -m http.server 8000 --directory docs
```

Open [localhost:8000](http://localhost:8000). To rebuild the data:

```bash
python -m pip install -r requirements.txt
python build.py
```

If an elevation tile is missing from `inputs/terrarium/`, the build says which one and where to download it. As long as the grid hasn't changed, it reuses the elevation already in `docs/data/world.json`.

For GitHub Pages, publish from **`main` → `/docs`**. Keep `docs/index.html` and its sibling folders `css/`, `js/`, and `data/` together.

## Sources and credits

- **DOSM state GDP and population**, CC BY 4.0. [Real GDP by state](https://data.gov.my/data-catalogue/gdp_state_real_supply) · [Population by state](https://open.dosm.gov.my/data-catalogue/population_state)
- **DOSM district data**, CC BY 4.0. [Population by district](https://open.dosm.gov.my/data-catalogue/population_district) · [Household income](https://open.dosm.gov.my/data-catalogue/hh_income_district) · [Poverty](https://open.dosm.gov.my/data-catalogue/hh_poverty_district) · [Inequality](https://open.dosm.gov.my/data-catalogue/hh_inequality_district) · [Labour force](https://open.dosm.gov.my/data-catalogue/lfs_district) · [Real GDP by district](https://open.dosm.gov.my/data-catalogue/gdp_district_real_supply) · [Basic amenities](https://open.dosm.gov.my/data-catalogue/hh_access_amenities) · [Crop production](https://open.dosm.gov.my/data-catalogue/crops_district_production) · [Household income by state](https://open.dosm.gov.my/data-catalogue/hh_income_state) · [Poverty by state](https://open.dosm.gov.my/data-catalogue/hh_poverty_state)
- **Seaport cargo and container throughput**, Ministry of Transport Malaysia, *Transport Statistics Malaysia 2024*, Tables 3.1 and 3.5. [PDF](https://www.mot.gov.my/en/Statistik%20Tahunan%20Pengangkutan/Transport%20Statistics%20Malaysia%202024.pdf)
- **Langkawi visitor arrivals**, Langkawi Development Authority (LADA). [Statistics](https://lada.gov.my/en/statistics)
- **Malaysia ADM1 and ADM2 boundaries**, geoBoundaries and © OpenStreetMap contributors, ODbL 1.0. [States](https://www.geoboundaries.org/api/current/gbOpen/MYS/ADM1/) · [Districts](https://www.geoboundaries.org/api/current/gbOpen/MYS/ADM2/) · [Licence](https://www.openstreetmap.org/copyright)
- **Neighbouring country boundaries**, Natural Earth, public domain. [Source](https://www.naturalearthdata.com/downloads/50m-cultural-vectors/50m-admin-0-countries/)
- **Elevation**, Mapzen Terrain Tiles, Terrarium PNG mosaic. [AWS Open Data](https://registry.opendata.aws/terrain-tiles/)
- **Populated places and rivers**, Natural Earth, public domain. [Populated places](https://www.naturalearthdata.com/downloads/10m-cultural-vectors/10m-populated-places/) · [Rivers](https://www.naturalearthdata.com/downloads/10m-physical-vectors/10m-rivers-lake-centerlines/)
- **Original USACiv code and procedural art**, Andrej Karpathy, MIT. [Source archive](https://karpathy.ai/usaciv/usaciv-source.zip)

<details>
<summary>Photography credits</summary>

- Kuala Lumpur at dusk, Petronas Twin Towers from above, Rafflesia, Langkawi Sky Bridge, the wet market, kuih and the Malaysian table: supplied by DewPoint Analytics.
- Cameron Highlands by Vyacheslav Argenberg. [Photo](https://commons.wikimedia.org/wiki/File:BOH_tea_plantations,_Cameron_Highlands,_Pahang,_Malaysia.jpg) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- Mount Kinabalu by Lim Kelvin. [Photo](https://commons.wikimedia.org/wiki/File:Above_the_clouds_on_Mt_Kinabalu.jpg) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
- Mount Murud by Wilson Chin. [Photo](https://commons.wikimedia.org/wiki/File:View_of_mountain_ranges_from_the_summit_of_Mount_Murud.jpg) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
- Putra Mosque by Htenbos. [Photo and public-domain dedication](https://commons.wikimedia.org/wiki/File:Putrajaya_-_Putra_Mosque.jpg)

</details>
