from video_to_slide.main import self_test


def test_packaged_self_test_contract() -> None:
    assert self_test() == 0


def test_gui_app_initialization() -> None:
    import tkinter as tk
    from video_to_slide.gui import App


    try:
        root = tk.Tk()
    except tk.TclError:
        # Headless CI ortamlarında Tk başlatılamayabilir
        return

    try:
        app = App(root)
        assert app is not None
    finally:
        root.destroy()

