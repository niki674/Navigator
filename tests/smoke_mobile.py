"""Run with python -m tests.smoke_mobile in a Kivy environment with OpenGL."""
from kivy.clock import Clock
from apps.android.main import CampusApp


class Smoke(CampusApp):
    def on_start(self):
        Clock.schedule_once(self.check, .4)

    def check(self,*_):
        for slot,query in enumerate(['101','415']):
            self.nav.choose(self.nav.search(query)[0],slot)
        self.go.trigger_action(duration=0)
        assert self.nav.levels==[1,2,3,4]
        self.zoom(1.45)
        assert self.plan.cam.zoom>1
        self.zoom(1)
        for f in (2,3,4):
            self.go.trigger_action(duration=0)
            assert self.nav.floor==f
            self.plan.paint()
        self.swap()
        assert self.nav.levels==[4,3,2,1]
        self.clear()
        self.advance()
        assert self.popup
        self.popup.dismiss()
        Clock.schedule_once(lambda dt:self.stop(),.3)


if __name__=='__main__':
    Smoke().run()
