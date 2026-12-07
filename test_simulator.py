import unittest
from simulator import Simulation

class TestSimulation(unittest.TestCase):
    def test_start_ramp_stop(self):
        s=Simulation()
        self.assertEqual(s.state,"READY")
        self.assertTrue(s.start())
        s.advance(15)
        self.assertAlmostEqual(s.speed,180)
        self.assertGreater(s.metres,0)
        s.stop()
        s.advance(10)
        self.assertEqual(s.speed,0)
        self.assertEqual(s.state,"READY")

    def test_trips_ack_reset(self):
        for code in ["JAM","STEAM","DRIVE","SENSOR"]:
            with self.subTest(code=code):
                s=Simulation()
                s.start()
                s.advance(5)
                s.inject(code)
                self.assertFalse(s.commanded)
                self.assertIn(code,s.latched)
                s.ack()
                self.assertIn(code,s.acknowledged)
                self.assertFalse(s.reset())
                self.assertFalse(s.start())
                s.clear_faults()
                self.assertTrue(s.reset())
                self.assertFalse(s.commanded)
                self.assertTrue(s.start())

    def test_estop(self):
        s=Simulation()
        s.start()
        s.advance(10)
        s.emergency()
        s.advance(3)
        self.assertEqual(s.speed,0)
        self.assertEqual(s.state,"E-STOP")
        self.assertFalse(s.reset())
        s.release()
        self.assertEqual(s.state,"TRIPPED")
        self.assertFalse(s.start())
        self.assertTrue(s.reset())
        self.assertFalse(s.commanded)

    def test_recipe_cap(self):
        s=Simulation()
        s.configure("Double wall",250,165,10,0.18,True,True)
        self.assertEqual(s.speed_sp,140)
        s.start()
        s.advance(20)
        self.assertEqual(s.speed,140)

    def test_utility_and_cooling_interlock(self):
        s=Simulation()
        s.start()
        s.configure("B flute",180,165,10,0.18,False,True)
        self.assertFalse(s.commanded)
        self.assertFalse(s.start())
        s.advance(30)
        self.assertLess(s.temperature,135)
        s.configure("B flute",180,165,10,0.18,True,True)
        self.assertFalse(s.start())
        for _ in range(4): s.advance(30)
        self.assertTrue(s.start())

    def test_marker_historian(self):
        s=Simulation()
        s.start()
        s.advance(30)
        self.assertGreaterEqual(s.marker_count,1)
        self.assertGreater(len(s.history),20)
        self.assertTrue(any(e["Category"]=="VISION" for e in s.events))
        s.emergency()
        self.assertFalse(s.marker_pulse)

if __name__=="__main__":
    unittest.main()
