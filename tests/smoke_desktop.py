"""Run with python -m tests.smoke_desktop in the desktop environment."""
from apps.desktop.main import QApplication,Campus


def check():
    app=QApplication([])
    w=Campus()
    w.show()
    for k,s in enumerate(['101','415']):
        w.nav.choose(w.nav.search(s)[0],k)
    w.go.click()
    app.processEvents()
    assert not w.grab().isNull()
    for i in [2,3,4]:
        w.go.click()
        app.processEvents()
        assert w.nav.floor==i
    w.swap()
    assert w.nav.levels==[4,3,2,1]
    w.reset()
    assert not w.nav.route
    w.close()


if __name__=='__main__':
    check()
