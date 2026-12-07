"""Smoke test of the real Streamlit app and button interactions."""
from streamlit.testing.v1 import AppTest

at = AppTest.from_file("app.py").run(timeout=30)
assert not at.exception
at.toggle(key="live").set_value(False).run()

def click(label):
    global at
    at = next(b for b in at.button if b.label == label).click().run(timeout=20)
    assert not at.exception, list(at.exception)
    return at.session_state.sim

assert click("▶ START").commanded
assert click("Advance 1 second").speed > 0
assert click("Inject: Paper jam").latched == {"JAM"}
assert "JAM" in click("Acknowledge all alarms").acknowledged
assert click("RESET TRIP").latched == {"JAM"}
assert not click("Remove injected faults").faults
assert not click("RESET TRIP").latched
assert click("▶ START").commanded
assert click("⛔ E-STOP").estop
assert not click("Release E-stop").estop
assert not click("RESET TRIP").commanded
print("PASS: Streamlit HMI interaction sequence")
