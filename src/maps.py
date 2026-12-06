"""Interactive map of mine injury risk (notebook 07), as functions the pipeline and the notebook both call.

run() rebuilds figures/mine_injury_map.html and figures/map_state_rates_2021_2025.png from:
  data/processed/mine_year_exposure.csv.gz (notebook 02), data/raw/Mines.txt,
  data/processed/predictions_2026.csv (notebook 06; the forecast layer is skipped if missing) and
  the Census state and county boundary files in data/external/ (downloaded on first use).
"""
import urllib.request

import numpy as np
import pandas as pd
import geopandas as gpd

from src.msha import load_msha, injury_rate, DATA_PROCESSED, FIGURES
from src.config import (DATA_EXTERNAL, MAP_RECENT_YEARS as RECENT, MIN_STATE_YEAR_HOURS, MIN_COUNTY_HOURS,
                        MIN_MINE_HOURS)

CENSUS_URL = "https://www2.census.gov/geo/tiger/GENZ2024/shp/{}.zip"

# One colour scale for every layer (injuries per 200,000 hours)
RATE_BINS = [0, 1.5, 2, 2.5, 3, 4, 6, 1000]
RATE_COLORS = ["#ffffb2", "#fed976", "#feb24c", "#fd8d3c", "#fc4e2a", "#e31a1c", "#b10026"]
RATE_LABELS = ["< 1.5", "1.5–2", "2–2.5", "2.5–3", "3–4", "4–6", "6+"]
NO_DATA = "#d9d9d9"

BANDS = ["High", "Elevated", "Typical"]
BAND_COLORS = {"High": "#54278f", "Elevated": "#9e9ac8", "Typical": "#f2f0f7"}
COMMODITY_LABELS = {"Coal": "Coal", "Metal": "Metal", "Nonmetal": "Non-metal",
                    "Stone": "Stone", "SandAndGravel": "Sand & gravel"}

# Basemaps. OpenStreetMap's tile servers block maps opened as local files (403 "Access blocked") and CARTO now
# asks for an API key, so the map uses Esri's free light-grey canvas, with a "No basemap" option that needs no
# internet at all (the state, county and mine layers are drawn from the data inside the HTML file).
ESRI_GREY = ("https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/"
             "{z}/{y}/{x}")
ESRI_ATTR = "Tiles &copy; Esri &mdash; Esri, HERE, Garmin, &copy; OpenStreetMap contributors"


def rate_color(rate):
    if pd.isna(rate):
        return NO_DATA
    return RATE_COLORS[np.searchsorted(RATE_BINS, rate, side="right") - 1]


# ---------------------------------------------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------------------------------------------
def load_inputs():
    """Mine-year exposure table (mine-years with hours) and the Mines file's names, counties and coordinates."""
    mine_year = pd.read_csv(DATA_PROCESSED / "mine_year_exposure.csv.gz", dtype={"MINE_ID": str})
    mine_year = mine_year[mine_year["hours"] > 0]
    mines = load_msha("Mines.txt", usecols=["MINE_ID", "CURRENT_MINE_NAME", "FIPS_CNTY_CD", "FIPS_CNTY_NM",
                                            "LATITUDE", "LONGITUDE"])
    mines[["LATITUDE", "LONGITUDE"]] = mines[["LATITUDE", "LONGITUDE"]].apply(pd.to_numeric, errors="coerce")
    return mine_year, mines


def census_boundaries(name):
    """Download a Census cartographic boundary file (if needed) and return it in latitude/longitude (EPSG:4326)."""
    DATA_EXTERNAL.mkdir(parents=True, exist_ok=True)
    path = DATA_EXTERNAL / f"{name}.zip"
    if not path.exists():
        print(f"Downloading {name} ...")
        urllib.request.urlretrieve(CENSUS_URL.format(name), path)
    return gpd.read_file(path).to_crs("EPSG:4326")      # Census files are NAD83 (EPSG:4269); Folium needs 4326


def load_boundaries():
    states = census_boundaries("cb_2024_us_state_20m")[["STATEFP", "STUSPS", "NAME", "geometry"]]
    counties = census_boundaries("cb_2024_us_county_20m")[["STATEFP", "COUNTYFP", "GEOID", "NAME", "geometry"]]
    return states, counties


def clean_coordinates(mines, mine_year, states):
    """Mine points with plausible coordinates, flagged coords_ok when the point lies inside the recorded state."""
    valid = mines["LATITUDE"].between(13, 72) & mines["LONGITUDE"].between(-180, -64)
    pts = gpd.GeoDataFrame(mines[valid].copy(), crs="EPSG:4326",
                           geometry=gpd.points_from_xy(mines.loc[valid, "LONGITUDE"], mines.loc[valid, "LATITUDE"]))
    pts["STATE"] = pts["MINE_ID"].map(mine_year.drop_duplicates("MINE_ID").set_index("MINE_ID")["STATE"])
    joined = gpd.sjoin(pts, states[["STUSPS", "geometry"]], how="left", predicate="within")
    joined = joined[~joined.index.duplicated()]          # a point on a border can match two states
    pts["coords_ok"] = joined["STUSPS"] == pts["STATE"]
    return pts, valid


def state_year_rates(mine_year):
    """Injury rate per state and year; state-years under MIN_STATE_YEAR_HOURS are left blank (grey)."""
    sy = (mine_year.groupby(["STATE", "CAL_YR"])
          .agg(injuries=("injuries", "sum"), serious=("serious", "sum"), hours=("hours", "sum")).reset_index())
    sy["rate"] = injury_rate(sy["injuries"], sy["hours"])
    sy.loc[sy["hours"] < MIN_STATE_YEAR_HOURS, "rate"] = np.nan
    return sy


def slider_styles(states, state_year):
    """Inputs for TimeSliderChoropleth: the states drawn and feature id -> {timestamp: style}."""
    slider_states = states[states["STUSPS"].isin(state_year["STATE"])].reset_index(drop=True)
    years = sorted(state_year["CAL_YR"].unique())
    # mid-year timestamps, so the year label is the same in every time zone
    stamps = {yr: str(int(pd.Timestamp(f"{yr}-07-01").timestamp())) for yr in years}
    lookup = state_year.set_index(["STATE", "CAL_YR"])["rate"]
    styledict = {str(i): {stamps[yr]: {"color": rate_color(lookup.get((abbr, yr), np.nan)), "opacity": 0.75}
                          for yr in years}
                 for i, abbr in slider_states["STUSPS"].items()}
    return slider_states, styledict, years


def summarise(df, keys):
    out = df.groupby(keys).agg(injuries=("injuries", "sum"), serious=("serious", "sum"),
                               hours=("hours", "sum"), mines=("MINE_ID", "nunique")).reset_index()
    out["rate"] = injury_rate(out["injuries"], out["hours"]).round(2)
    out["serious_per_10M"] = (out["serious"] * 1e7 / out["hours"]).round(1)
    out["hours_M"] = (out["hours"] / 1e6).round(1)
    return out


def recent_layers(mine_year, mines, states, counties):
    """2021–2025 pooled state and county layers (matched by recorded FIPS codes, not by coordinates)."""
    recent = mine_year[mine_year["CAL_YR"].isin(RECENT)].merge(
        mines[["MINE_ID", "FIPS_CNTY_CD", "FIPS_CNTY_NM"]], on="MINE_ID", how="left")
    state_layer = states.merge(summarise(recent, ["STATE"]), left_on="STUSPS", right_on="STATE", how="inner")
    recent["GEOID"] = recent["STATE"].map(states.set_index("STUSPS")["STATEFP"]) + recent["FIPS_CNTY_CD"]
    county_recent = summarise(recent, ["GEOID", "STATE"])
    county_layer = counties.merge(county_recent, on="GEOID", how="inner")
    county_layer["enough_hours"] = county_layer["hours"] >= MIN_COUNTY_HOURS
    return recent, state_layer, county_layer, county_recent


def mine_layer(recent, mine_points):
    """Per-mine 2021–2025 totals for mines with checked coordinates; big_mines are those drawn as circles."""
    mr = (recent.groupby("MINE_ID")
          .agg(hours=("hours", "sum"), injuries=("injuries", "sum"), serious=("serious", "sum"),
               commodity=("PRIMARY_CANVASS", "first"), mine_type=("CURRENT_MINE_TYPE", "first"),
               state=("STATE", "first")).reset_index())
    mr["rate"] = injury_rate(mr["injuries"], mr["hours"])
    mr = mr.merge(mine_points.loc[mine_points["coords_ok"], ["MINE_ID", "CURRENT_MINE_NAME", "LATITUDE", "LONGITUDE"]],
                  on="MINE_ID", how="inner")
    big = mr[mr["hours"] >= MIN_MINE_HOURS].sort_values("hours", ascending=False)
    return mr, big


def load_forecast(mine_points, path=DATA_PROCESSED / "predictions_2026.csv"):
    """Notebook 06's 2026 forecast with coordinates attached (None if the file is missing)."""
    if not path.exists():
        return None, 0
    fc = pd.read_csv(path, dtype={"MINE_ID": str})
    n_all = len(fc)
    fc = fc.merge(mine_points.loc[mine_points["coords_ok"], ["MINE_ID", "CURRENT_MINE_NAME", "LATITUDE", "LONGITUDE"]],
                  on="MINE_ID", how="inner")
    return fc, n_all


# ---------------------------------------------------------------------------------------------------------------
# Map
# ---------------------------------------------------------------------------------------------------------------
def add_basemaps(fmap):
    """Esri light-grey basemap (default) plus an empty 'No basemap' choice that works offline."""
    import folium
    folium.TileLayer(tiles=ESRI_GREY, attr=ESRI_ATTR, name="Light grey basemap (Esri)", max_zoom=16).add_to(fmap)
    folium.FeatureGroup(name="No basemap", overlay=False, control=True).add_to(fmap)
    return fmap


def legend_html(with_forecast):
    sw = lambda c, label, round_=False: (
        f"<div><span style='display:inline-block;width:14px;height:14px;background:{c};border:1px solid #999;"
        f"{'border-radius:50%;' if round_ else ''}margin-right:6px;vertical-align:middle'></span>{label}</div>")
    body = "".join(sw(c, lab) for c, lab in zip(RATE_COLORS + [NO_DATA], RATE_LABELS + ["Too few hours"]))
    if with_forecast:
        body += "<div style='margin-top:6px'><b>2026 forecast</b></div>" + "".join(
            sw(BAND_COLORS[b], b, True) for b in BANDS)
    return ("<div style='position:fixed; bottom:30px; right:10px; z-index:1000; background:white; padding:8px 10px;"
            "border-radius:6px; box-shadow:0 1px 4px rgba(0,0,0,.3); font-family:Arial; font-size:12px; line-height:1.6'>"
            f"<b>Injuries per<br>200,000 hours</b>{body}</div>")


TITLE_HTML = (
    "<div style='position:fixed; bottom:30px; left:10px; z-index:1000; background:white; padding:8px 12px;"
    "border-radius:6px; box-shadow:0 1px 4px rgba(0,0,0,.3); font-family:Arial; font-size:13px; max-width:360px'>"
    "<b style='font-size:15px'>Injury risk in U.S. mines</b><br>"
    "Operator injuries per 200,000 hours worked (MSHA data). "
    "The slider (top) shows state rates for 2000–2025; mines, counties and the heat map show 2021–2025. "
    "Grey = too few hours for a reliable rate. "
    "Purple layers (off by default) show the model's 2026 forecast.</div>")


def build_map(slider_states, styledict, state_layer, county_layer, big_mines, mine_recent, forecast):
    import folium
    from folium.plugins import HeatMap, TimeSliderChoropleth

    fmap = folium.Map(location=[39.5, -98.5], zoom_start=4, tiles=None)
    add_basemaps(fmap)

    # Layer 1: state rate by year, with a slider
    TimeSliderChoropleth(
        slider_states.to_json(), styledict=styledict, name="State injury rate (2000–2025 slider)",
        date_options="YYYY", init_timestamp=-1,      # show the year only; open on 2025
        stroke_opacity=0.5, stroke_width=0.6, stroke_color="#555555",
    ).add_to(fmap)

    # Layer 2: invisible state shapes that show 2021–2025 numbers on hover
    folium.GeoJson(
        state_layer[["NAME", "rate", "serious_per_10M", "injuries", "hours_M", "mines", "geometry"]],
        name="State details on hover (2021–2025)",
        style_function=lambda f: {"fillOpacity": 0, "color": "transparent"},
        tooltip=folium.GeoJsonTooltip(
            fields=["NAME", "rate", "serious_per_10M", "injuries", "hours_M", "mines"],
            aliases=["State:", "Injuries per 200k h:", "Serious per 10M h:", "Injuries:", "Hours (millions):", "Mines:"],
            localize=True),
    ).add_to(fmap)

    # Layer 3: county rates (off by default)
    folium.GeoJson(
        county_layer[["NAME", "STATE", "rate", "serious_per_10M", "injuries", "hours_M", "mines", "enough_hours",
                      "geometry"]],
        name="County injury rate (2021–2025)", show=False,
        style_function=lambda f: {
            "fillColor": rate_color(f["properties"]["rate"]) if f["properties"]["enough_hours"] else NO_DATA,
            "fillOpacity": 0.75, "color": "#777777", "weight": 0.3},
        tooltip=folium.GeoJsonTooltip(
            fields=["NAME", "STATE", "rate", "serious_per_10M", "injuries", "hours_M", "mines"],
            aliases=["County:", "State:", "Injuries per 200k h:", "Serious per 10M h:", "Injuries:",
                     "Hours (millions):", "Mines:"], localize=True),
    ).add_to(fmap)

    # Layer 4: mines, one switchable group per commodity
    max_hours = big_mines["hours"].max()
    for code_, label in COMMODITY_LABELS.items():
        group = folium.FeatureGroup(name=f"Mines: {label}")
        for m in big_mines[big_mines["commodity"] == code_].itertuples():
            folium.CircleMarker(
                location=[m.LATITUDE, m.LONGITUDE], radius=3 + 12 * np.sqrt(m.hours / max_hours),
                color="#333333", weight=0.6, fill=True, fill_color=rate_color(m.rate), fill_opacity=0.85,
                tooltip=(f"<b>{m.CURRENT_MINE_NAME}</b><br>{label} · {m.mine_type} · {m.state}<br>"
                         f"Injury rate: {m.rate:.1f} per 200k h<br>Injuries: {m.injuries} "
                         f"(serious: {m.serious})<br>Hours: {m.hours / 1e6:.2f} million"),
            ).add_to(group)
        group.add_to(fmap)

    # Layer 5: serious-injury heat map (off by default), weighted by serious injuries at each mine
    serious_points = mine_recent[mine_recent["serious"] > 0]
    HeatMap(serious_points[["LATITUDE", "LONGITUDE", "serious"]].values.tolist(),
            name="Serious-injury heat map (2021–2025)", show=False, radius=14, blur=18, min_opacity=0.3).add_to(fmap)

    # Layer 6: 2026 forecast bands (off by default); High drawn last so it sits on top
    if forecast is not None:
        max_hours_2025 = forecast["hours"].max()
        for band in ["Typical", "Elevated", "High"]:
            group = folium.FeatureGroup(name=f"2026 forecast: {band}", show=False)
            for m in forecast[forecast["priority_band"] == band].itertuples():
                label = COMMODITY_LABELS.get(m.PRIMARY_CANVASS, m.PRIMARY_CANVASS)
                folium.CircleMarker(
                    location=[m.LATITUDE, m.LONGITUDE], radius=3 + 10 * np.sqrt(m.hours / max_hours_2025),
                    color="#333333", weight=0.6, fill=True, fill_color=BAND_COLORS[band], fill_opacity=0.9,
                    tooltip=(f"<b>{m.CURRENT_MINE_NAME}</b><br>{label} · {m.CURRENT_MINE_TYPE} · {m.STATE}<br>"
                             f"<b>2026 forecast: {m.predicted_rate_2026:.1f} per 200k h ({band})</b><br>"
                             f"2025 rate: {m.rate:.1f} ({m.injuries} injuries) · 3-year rate: {m.rate_3yr:.1f}<br>"
                             f"Hours in 2025: {m.hours / 1e6:.2f} million"),
                ).add_to(group)
            group.add_to(fmap)

    folium.LayerControl(collapsed=False).add_to(fmap)
    fmap.get_root().html.add_child(folium.Element(legend_html(forecast is not None)))
    fmap.get_root().html.add_child(folium.Element(TITLE_HTML))
    return fmap


def static_state_map(state_layer, path=FIGURES / "map_state_rates_2021_2025.png"):
    """2021–2025 state rates, lower 48 in an equal-area projection, for the written report."""
    import matplotlib.pyplot as plt
    lower48 = state_layer[~state_layer["STUSPS"].isin(["AK", "HI", "PR", "GU", "VI", "AS", "MP"])].to_crs("EPSG:5070")
    fig, ax = plt.subplots(figsize=(11, 6.5))
    fill = np.where(lower48["hours_M"] >= 5, lower48["rate"].map(rate_color), NO_DATA)  # grey: < 5M hours
    lower48.plot(ax=ax, color=fill, edgecolor="white", linewidth=0.6)
    for _, row in lower48.iterrows():
        if row["hours_M"] >= 20:
            p = row.geometry.representative_point()
            ax.annotate(f"{row['rate']:.1f}", (p.x, p.y), ha="center", va="center", fontsize=8, color="#222222")
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in RATE_COLORS + [NO_DATA]]
    ax.legend(handles, RATE_LABELS + ["< 5M hours"], title="Injuries per\n200,000 hours", loc="lower left",
              fontsize=9, frameon=False)
    ax.set_title("Operator injury rate by state, 2021–2025 (labels: states with ≥ 20 million hours)")
    ax.set_axis_off()
    plt.tight_layout()
    fig.savefig(path, dpi=200)
    return fig, ax


def static_spatial_check_map(states, path_in=DATA_PROCESSED / "spatial_by_state_06.csv",
                             path=FIGURES / "map_spatial_check_06.png"):
    """Notebook 06's spatial check on a map: D² of the 2021-2024 forecasts in each state, from a model that never saw
    the state or those years. States pooled into 'other states' share one value and are hatched. Returns None if
    notebook 06 has not written the file yet."""
    import matplotlib.pyplot as plt
    from matplotlib.colors import BoundaryNorm, ListedColormap
    if not path_in.exists():
        return None
    sp = pd.read_csv(path_in)
    own = sp[sp["state"] != "other states"].set_index("state")
    other = sp.loc[sp["state"] == "other states", "D2_model"]
    lower48 = states[~states["STUSPS"].isin(["AK", "HI", "PR", "GU", "VI", "AS", "MP"])].to_crs("EPSG:5070").copy()
    lower48["D2"] = lower48["STUSPS"].map(own["D2_model"])
    lower48["pooled"] = lower48["D2"].isna()
    if len(other):
        lower48.loc[lower48["pooled"], "D2"] = float(other.iloc[0])
    bins = [0, 0.05, 0.10, 0.20, 0.30, 0.40, 1.0]
    colors = ["#e8f0fb", "#c4d8f3", "#93b9ea", "#5f9ae3", "#2a78d6", "#1a4f99"]
    cmap, norm = ListedColormap(colors), BoundaryNorm(bins, len(colors))
    fig, ax = plt.subplots(figsize=(11, 6.5))
    lower48.plot(ax=ax, column="D2", cmap=cmap, norm=norm, edgecolor="white", linewidth=0.6)
    lower48[lower48["pooled"]].plot(ax=ax, facecolor="none", edgecolor="#898781", hatch="///", linewidth=0)
    for _, row in lower48[~lower48["pooled"]].iterrows():
        p = row.geometry.representative_point()
        ax.annotate(f"{row['D2'] * 100:.0f}", (p.x, p.y), ha="center", va="center", fontsize=8,
                    color="white" if row["D2"] >= 0.30 else "#222222")
    labels = ["< 5%", "5–10%", "10–20%", "20–30%", "30–40%", "40%+"]
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in colors]
    handles.append(plt.Rectangle((0, 0), 1, 1, facecolor="white", edgecolor="#898781", hatch="///"))
    ax.legend(handles, labels + [f"pooled small states ({float(other.iloc[0]) * 100:.0f}%)" if len(other) else "pooled"],
              title="D², held-out state", loc="lower left", fontsize=9, frameon=False)
    ax.set_title("Forecast accuracy in states the model never saw (2021–2024): best in the coal states")
    ax.set_axis_off()
    plt.tight_layout()
    fig.savefig(path, dpi=200)
    return fig, ax


# ---------------------------------------------------------------------------------------------------------------
# Pipeline entry point
# ---------------------------------------------------------------------------------------------------------------
def run(verbose=True):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    log = print if verbose else (lambda *a, **k: None)

    mine_year, mines = load_inputs()
    states, counties = load_boundaries()
    mine_points, _ = clean_coordinates(mines, mine_year, states)
    state_year = state_year_rates(mine_year)
    slider_states, styledict, _ = slider_styles(states, state_year)
    recent, state_layer, county_layer, _ = recent_layers(mine_year, mines, states, counties)
    mine_recent, big_mines = mine_layer(recent, mine_points)
    forecast, n_all = load_forecast(mine_points)
    if forecast is None:
        log("maps: predictions_2026.csv not found, forecast layer skipped (run stage 06 first)")

    FIGURES.mkdir(parents=True, exist_ok=True)
    fmap = build_map(slider_states, styledict, state_layer, county_layer, big_mines, mine_recent, forecast)
    map_path = FIGURES / "mine_injury_map.html"
    fmap.save(map_path)
    fig, _ = static_state_map(state_layer)
    plt.close(fig)
    out = static_spatial_check_map(states)
    if out is not None:
        plt.close(out[0])
    log(f"maps: {len(big_mines):,} mines drawn, {0 if forecast is None else len(forecast):,} of {n_all:,} forecast "
        f"mines placed; saved {map_path.name} ({map_path.stat().st_size / 1e6:.1f} MB)")
    return map_path


if __name__ == "__main__":
    run()
