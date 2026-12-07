import time
import pandas as pd
import streamlit as st
import altair as alt
from simulator import Simulation, RECIPES, FAULTS

st.set_page_config(page_title="Corrugator HMI | Training Station", page_icon="⚙️", layout="wide")
st.markdown("""
<style>
.block-container{padding-top:1.5rem;max-width:1440px}
[data-testid="stMetric"]{border:1px solid #2B3949;background:#121D29;border-radius:10px;padding:13px}
[data-testid="stMetricLabel"]{color:#9BAEBF}
[data-testid="stMetricValue"]{font-variant-numeric:tabular-nums}
.hmi-tag{font-size:.73rem;letter-spacing:.16em;color:#8FA6BA;font-weight:700}
.station{padding:16px;background:#121D29;border:1px solid #2A3D50;border-radius:10px}
.status{font-size:1.1rem;font-weight:800;letter-spacing:.08em}
.pipe{color:#688294;text-align:center;font-size:.78rem;margin:8px 0}
.screen{background:#0C1620;padding:12px;border:1px solid #263B4A;border-radius:8px;color:#B8CDDC}
</style>
""", unsafe_allow_html=True)

if "sim" not in st.session_state:
    st.session_state.sim = Simulation()
    st.session_state.last_tick = time.monotonic()
sim = st.session_state.sim

with st.sidebar:
    st.markdown("### ⚙️ HMI / TRAINER")
    st.caption("SINGLE FACER • SIMULATION ONLY")
    live = st.toggle("Live simulation", value=True, key="live")
    st.caption("Live: updates once per second. Paused: step using the button.")
    if st.button("Advance 1 second", disabled=live, width='stretch'):
        sim.advance(1)
    st.divider()
    st.subheader("Recipe & setpoints")
    recipe = st.selectbox("Board recipe", list(RECIPES), key="recipe")
    speed = st.slider("Line speed setpoint (m/min)", 0, 250, 180, key="speed_sp")
    if speed > RECIPES[recipe]:
        st.warning(f"Training recipe limit: {RECIPES[recipe]} m/min. Applied demand is capped.")
    temp = st.slider("Roll temperature setpoint (°C)", 140, 180, 165)
    steam = st.slider("Steam setpoint (bar)", 6.0, 12.0, 10.0, step=0.5)
    glue = st.slider("Starch gap setpoint (mm)", 0.08, 0.30, 0.18, step=0.01)
    heating = st.toggle("Enable steam simulation", value=True)
    glue_on = st.toggle("Enable starch simulation", value=True)
    sim.configure(recipe, speed, temp, steam, glue, heating, glue_on)
    st.divider()
    st.caption("Training limits and physics are illustrative assumptions, not OEM specifications.")
    if st.button("New simulation session", width='stretch'):
        for key in list(st.session_state):
            del st.session_state[key]
        st.rerun()
    st.caption("v0.1 • Offline • No PLC connection")

# Reset time anchor on a full app run so browser inactivity/paused time cannot accumulate.
st.session_state.last_tick = time.monotonic()

def pill(label, good):
    c = "#34D7A7" if good else "#FF6476"
    return f"<span style='color:{c};font-weight:700'>● {label}</span>"

def station(name, tag, value, ok, extra):
    st.markdown(f"""<div class="station"><div class="hmi-tag">{tag}</div>
    <h4 style="margin:6px 0">{name}</h4><div style="font-size:1.55rem;font-weight:750">{value}</div>
    <p style="margin:8px 0 0">{pill("AVAILABLE" if ok else "CHECK",ok)}</p>
    <small style="color:#9BAEBF">{extra}</small></div>""", unsafe_allow_html=True)

def synoptic():
    running = sim.speed > 0.5
    status = "#24CDB0" if sim.commanded else "#F5BC64" if running else "#758A9C"
    flow = "#F2B65E"
    pulse = "#FBE34F" if sim.marker_pulse else "#668396"
    jam = "#FF6379" if "JAM" in sim.faults else "#587284"
    dash = " ".join(str(x) for x in [15,10])
    moving = "<animate attributeName='stroke-dashoffset' from='25' to='0' dur='.5s' repeatCount='indefinite'/>" if running else ""
    svg = f"""
    <svg viewBox="0 0 960 240" role="img" aria-label="Single facer process diagram, web moves from reel stand to preheater, corrugating rolls, starch section and marker sensor" xmlns="http://www.w3.org/2000/svg" style="width:100%;height:auto;max-height:260px;background:#0E1924;border:1px solid #2A3D50;border-radius:12px">
    <defs>
      <pattern id="grid" width="24" height="24" patternUnits="userSpaceOnUse">
        <path d="M 24 0 L 0 0 0 24" fill="none" stroke="#20303D" stroke-width="0.5"/>
      </pattern>
      <marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0 L10 5 L0 10Z" fill="{flow}"/></marker>
    </defs>
    <rect width="960" height="240" fill="url(#grid)"/>
    <g fill="#8EA4B7" font-family="monospace" font-size="12">
      <text x="32" y="30">01 REEL STAND</text><text x="241" y="30">02 PREHEAT</text><text x="430" y="30">03 SINGLE FACER</text><text x="644" y="30">04 STARCH</text><text x="824" y="30">05 VISION</text>
    </g>
    <path d="M60 190 H892" stroke="#536A7A" stroke-width="2"/>
    <g fill="#213346" stroke="#557086" stroke-width="2">
      <circle cx="90" cy="101" r="45"/><circle cx="90" cy="101" r="33" fill="none"/><circle cx="90" cy="101" r="19" fill="none"/><circle cx="90" cy="101" r="6" fill="#7893A4"/>
      <circle cx="90" cy="171" r="16"/><path d="M65 190V140H115V190" fill="none"/>
      <circle cx="285" cy="117" r="48" fill="#263849" stroke="#E59E55" stroke-width="4"/>
      <circle cx="455" cy="109" r="32" stroke="{status}" stroke-width="3"/><circle cx="455" cy="174" r="32" stroke="{status}" stroke-width="3"/>
      <circle cx="640" cy="164" r="22" stroke="#65AED9" stroke-width="3"/><rect x="596" y="183" width="88" height="18" rx="5" fill="#284356" stroke="#65AED9"/>
      <rect x="826" y="63" width="48" height="28" rx="5" stroke="{pulse}" stroke-width="2"/>
    </g>
    <g stroke="#688296" stroke-width="3">
      <path d="M285 90V144 M258 117H312"/><path d="M455 87V131 M433 109H477"/><path d="M455 152V196 M433 174H477"/>
    </g>
    <path d="M90 56 C160 56 190 68 239 100 Q285 179 332 128 H420 Q455 142 488 142 H616 Q640 142 662 142 H912" fill="none" stroke="#705C40" stroke-width="9" stroke-linecap="round"/>
    <path d="M90 56 C160 56 190 68 239 100 Q285 179 332 128 H420 Q455 142 488 142 H616 Q640 142 662 142 H912" fill="none" stroke="{flow}" stroke-width="3" stroke-dasharray="{dash}" stroke-linecap="round" marker-end="url(#arrow)">{moving}</path>
    <path d="M850 91V139" stroke="{pulse}" stroke-width="2" stroke-dasharray="4 3"/>
    <rect x="{844 if sim.marker_pulse else 690 + (sim.metres % 50)/50*154:.1f}" y="136" width="12" height="12" rx="2" fill="#FBE34F"/>
    <rect x="506" y="154" width="100" height="24" rx="5" fill="#1B2A36" stroke="{jam}"/>
    <text x="556" y="170" fill="{jam}" text-anchor="middle" font-size="11" font-family="monospace">{"JAM" if "JAM" in sim.faults else "WEB CLEAR"}</text>
    <g font-family="monospace" font-size="12" fill="#A3BDCF" text-anchor="middle">
        <text x="90" y="221">WEB IN</text><text x="285" y="221">{sim.temperature:.1f} °C</text><text x="455" y="221">{sim.speed:.1f} m/min</text><text x="640" y="221">{sim.glue_sp:.2f} mm</text><text x="850" y="221">{"DETECTED" if sim.marker_pulse else "MONITOR"}</text>
    </g>
    </svg>"""
    st.markdown("\n".join(line.strip() for line in svg.splitlines()), unsafe_allow_html=True)

def chart(df, columns, title, ylabel):
    data = df[["Time (s)", *columns]].melt("Time (s)", var_name="Signal", value_name="Value")
    c = alt.Chart(data).mark_line(strokeWidth=2).encode(
        x=alt.X("Time (s):Q", title="Simulated time (s)", scale=alt.Scale(zero=False)),
        y=alt.Y("Value:Q", title=ylabel),
        color=alt.Color("Signal:N", scale=alt.Scale(range=["#28CCB2", "#F2B65E"]), legend=alt.Legend(orient="bottom")),
        tooltip=[alt.Tooltip("Time (s):Q",format=".1f"),"Signal:N",alt.Tooltip("Value:Q", format=".2f")]
    ).properties(title=title,height=205).interactive()
    st.altair_chart(c, width='stretch')

@st.fragment(run_every=1 if live else None)
def screen():
    current = time.monotonic()
    if live:
        sim.advance(min(2, max(0, current - st.session_state.last_tick)))
    st.session_state.last_tick = current
    # Controls first, allowing the rest of the panel to reflect commanded changes immediately.
    st.markdown('<div class="hmi-tag">IVORY AUTOMATION / PROCESS TRAINING / SF-01</div>', unsafe_allow_html=True)
    st.title("Corrugator HMI")
    st.caption("Operator training station · Original simulation · No actual machine connection")
    ctl = st.columns([1, 1, 1, 1, 1])
    ctl[0].button("▶ START", type="primary", width='stretch', disabled=sim.commanded, on_click=sim.start)
    ctl[1].button("■ STOP", width='stretch', on_click=sim.stop)
    ctl[2].button("⛔ E-STOP", width='stretch', disabled=sim.estop, on_click=sim.emergency)
    ctl[3].button("Release E-stop", width='stretch', disabled=not sim.estop, on_click=sim.release)
    ctl[4].button("RESET TRIP", width='stretch', disabled=not sim.latched, on_click=sim.reset)
    state_color = "#34D7A7" if sim.state in ("RUNNING", "READY", "STARTING") else "#FF6476" if sim.state in ("E-STOP","TRIPPED") else "#F3BA5B"
    st.markdown(f'<div class="screen"><span class="status" style="color:{state_color}">● {sim.state}</span> &nbsp; | &nbsp; {sim.recipe} &nbsp; | &nbsp; SIM TIME {sim.time:,.1f} s &nbsp; | &nbsp; {len(sim.active | sim.latched)} ALARMS &nbsp; | &nbsp; {"LIVE" if live else "PAUSED"}</div>', unsafe_allow_html=True)
    if sim.latched:
        st.error("TRIP LATCHED — " + ", ".join(FAULTS[c][0] for c in sorted(sim.latched)) + ". Resolve simulated causes, reset, and press Start.")
    elif not all(sim.permissives.values()) and not sim.commanded:
        st.warning("Start inhibited. Inspect the permissive list below.")
    m = st.columns(5)
    m[0].metric("Line speed · m/min", f"{sim.speed:.1f}", f"SP {sim.speed_sp:.0f}", delta_color="off")
    m[1].metric("Roll temp · °C",f"{sim.temperature:.1f}",f"SP {sim.temperature_sp:.0f}",delta_color="off")
    m[2].metric("Steam · bar",f"{sim.steam:.1f}",f"SP {sim.steam_sp:.1f}",delta_color="off")
    m[3].metric("Drive load",f"{sim.load:.1f}%")
    m[4].metric("Board produced",f"{sim.metres:,.1f} m")
    overview, trends, alarms, io, train = st.tabs(["Process overview", "Live trends", "Alarm console", "PLC I/O (virtual)", "Fault training"])
    with overview:
        st.subheader("Single facer • process synoptic")
        st.markdown("**Paper and board flow →**")
        synoptic()
        cols = st.columns(4)
        with cols[0]:
            station("Reel stand","RS-01","WEB FEED", "JAM" not in sim.faults, "Liner + fluting supply")
        with cols[1]:
            station("Preheater","PH-01",f"{sim.temperature:.0f} °C",sim.temperature >= 135,"Simulated roll temperature")
        with cols[2]:
            station("Corrugating rolls","SF-01",f"{sim.speed:.1f} m/min",not sim.latched,"Main drive and flute formation")
        with cols[3]:
            station("Starch & delivery","ST-01",f"{sim.glue_sp:.2f} mm",sim.glue_enabled and sim.glue_level>15,"Starch gap • board outlet")
        x, y, z = st.columns(3)
        with x:
            st.markdown("**Starch tank**")
            st.progress(sim.glue_level/100, text=f"{sim.glue_level:.1f}% available")
            st.caption("Material consumption increases with production.")
        with y:
            st.markdown("**Drive demand**")
            st.progress(min(1,sim.load/100), text=f"{sim.load:.1f}% simulated utilization")
            st.caption("Load responds to actual line speed.")
        with z:
            st.markdown("**Starter-point detector**")
            st.markdown(pill("YELLOW MARKER DETECTED", True) if sim.marker_pulse else pill("SENSOR FAULT",False) if "SENSOR" in sim.faults else "Waiting for yellow marker", unsafe_allow_html=True)
            st.metric("Markers detected",sim.marker_count)
            st.caption("Virtual marker every 50 m; output pulse 1.5 s. No physical actuation.")
        st.subheader("Start permissives")
        p = st.columns(2)
        for i,(label,ok) in enumerate(sim.permissives.items()):
            p[i%2].markdown(pill(label,ok), unsafe_allow_html=True)
    with trends:
        st.subheader("Process historian")
        df = pd.DataFrame(sim.history)
        st.caption("Last 600 samples · approximately 10 minutes in live mode · scroll/zoom the charts")
        a,b = st.columns(2)
        with a: chart(df,["Speed (m/min)","Speed SP (m/min)"],"Line speed / setpoint", "m/min")
        with b: chart(df,["Temperature (°C)","Temperature SP (°C)"],"Roll temperature / setpoint", "°C")
        a,b = st.columns(2)
        with a: chart(df,["Steam (bar)"],"Steam pressure","bar")
        with b: chart(df,["Drive load (%)","Starch (%)"],"Drive load & starch level","%")
        st.download_button("Download historian CSV",df.to_csv(index=False),"hmi_history.csv","text/csv",key="history_csv")
    with alarms:
        st.subheader("Active & latched alarms")
        if st.button("Acknowledge all alarms",width='stretch'):
            sim.ack()
        records = [{"Code":c,"Description":FAULTS[c][0],"Severity":FAULTS[c][1],"Active":c in sim.active,"Latched":c in sim.latched,"Acknowledged":c in sim.acknowledged,"Training recovery":FAULTS[c][2]} for c in sorted(sim.active|sim.latched)]
        if records:
            st.dataframe(pd.DataFrame(records),hide_index=True,width='stretch')
        else:
            st.success("No active or latched alarms.")
        st.subheader("Event journal")
        events = pd.DataFrame(sim.events[::-1])
        st.dataframe(events,hide_index=True,width='stretch',height=300)
        st.download_button("Download event journal CSV",events.to_csv(index=False),"hmi_events.csv","text/csv",key="events_csv")
    with io:
        st.subheader("Virtual PLC tag monitor")
        rows = [
            ("DI_001","DI","E-stop healthy",str(not sim.estop),"%I0.0"),
            ("DI_002","DI","Web path clear",str("JAM" not in sim.faults),"%I0.1"),
            ("DI_003","DI","Marker detected",str(sim.marker_pulse),"%I0.2"),
            ("DI_004","DI","Web sensor healthy",str("SENSOR" not in sim.faults),"%I0.3"),
            ("DO_001","DO","Run command",str(sim.commanded),"%Q0.0"),
            ("DO_002","DO","Simulated marker output",str(sim.marker_pulse),"%Q0.1"),
            ("DO_003","DO","Trip indication",str(bool(sim.latched)),"%Q0.2"),
            ("AI_001","AI","Actual speed",f"{sim.speed:.2f} m/min","Virtual"),
            ("AI_002","AI","Roll temperature",f"{sim.temperature:.2f} °C","Virtual"),
            ("AI_003","AI","Steam pressure",f"{sim.steam:.2f} bar","Virtual"),
            ("AO_001","AO","Speed demand",f"{sim.speed_sp if sim.commanded else 0:.2f} m/min","Virtual"),
        ]
        st.dataframe(pd.DataFrame(rows,columns=["Tag","Type","Description","Value","Example address"]),hide_index=True,width='stretch')
        st.info("Teaching addresses only. These are not the addresses of your plant or BHS machine.")
    with train:
        st.subheader("Instructor controls • inject virtual faults")
        st.write("Practice diagnosing a simulated fault, acknowledging it, resolving it, resetting the trip, and restarting. No control reaches real equipment.")
        c = st.columns(2)
        for i, code in enumerate(["JAM","STEAM","DRIVE","SENSOR"]):
            if c[i%2].button(f"Inject: {FAULTS[code][0]}",key=f"inject_{code}",disabled=code in sim.faults,width='stretch'):
                sim.inject(code)
                st.rerun()
        a,b = st.columns(2)
        if a.button("Remove injected faults",width='stretch'):
            sim.clear_faults()
            st.rerun(scope="app")
        if b.button("Refill starch tank",width='stretch'):
            sim.refill()
            st.rerun(scope="app")
        st.markdown("**Practice scenario**")
        st.markdown("1. Start the simulator and change the speed demand.\n2. Inject a paper jam and inspect the alarm console.\n3. Acknowledge the alarm and attempt to reset while the fault is present.\n4. Remove the injected jam, reset, and start again.\n5. Monitor the virtual starter-point signal as production accumulates.")
        st.warning("Synthetic machine model. Never use these training thresholds or actions as instructions for actual corrugator operation or safety logic.")

screen()
