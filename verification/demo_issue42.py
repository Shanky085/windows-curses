"""Small cross-platform curses demonstration for the README screenshot."""
import curses

OPTIONS = ("Files", "Settings", "Help")

def main(screen):
    screen.keypad(True)
    try:
        curses.curs_set(0)
    except curses.error:
        pass
    curses.start_color()
    curses.init_pair(1, curses.COLOR_BLACK, curses.COLOR_CYAN)
    curses.init_pair(2, curses.COLOR_GREEN, curses.COLOR_BLACK)
    selected = 0
    while True:
        screen.erase()
        screen.box()
        screen.addstr(1, 3, "Python curses on Windows", curses.A_BOLD)
        screen.addstr(3, 3, "An interactive menu using the standard curses API")
        for i, label in enumerate(OPTIONS):
            attr = curses.color_pair(1) if i == selected else curses.A_NORMAL
            screen.addstr(5 + i * 2, 4, ("> " if i == selected else "  ") + label.ljust(20), attr)
        screen.addstr(11, 3, "Selected: " + OPTIONS[selected], curses.color_pair(2))
        screen.addstr(13, 3, "Up/Down: navigate    Q: quit")
        screen.refresh()
        key = screen.getch()
        if key in (ord("q"), ord("Q")):
            return
        if key == curses.KEY_DOWN:
            selected = (selected + 1) % len(OPTIONS)
        elif key == curses.KEY_UP:
            selected = (selected - 1) % len(OPTIONS)

if __name__ == "__main__":
    curses.wrapper(main)
