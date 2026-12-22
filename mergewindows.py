import sublime
import sublime_plugin


class mergewindows(sublime_plugin.WindowCommand):
    def run(self):
        for wnd in sublime.windows():
            if wnd.window_id == self.window.window_id:
                continue

            for oldview in wnd.views():
                self.move(oldview)

    def move(self, oldview):
        # A view that is still loading has no content to copy yet
        if oldview.is_loading():
            return

        fname = oldview.file_name()

        if fname is not None:
            newview = self.window.open_file(fname)
        else:
            newview = self.window.new_file()
            newview.set_name(oldview.name())
            syntax = oldview.settings().get('syntax')
            if syntax:
                newview.set_syntax_file(syntax)

        finish_move(oldview, newview)


def finish_move(oldview, newview):
    if not (oldview.is_valid() and newview.is_valid()):
        return

    # open_file() loads in the background, and edits made before it ends are lost
    if newview.is_loading():
        sublime.set_timeout(lambda: finish_move(oldview, newview), 50)
        return

    content = get_content(oldview)

    if not newview.is_dirty():
        if get_content(newview) != content:
            newview.run_command('merge_windows_set_content', {"content": content})

        if newview.line_endings() != oldview.line_endings():
            newview.set_line_endings(oldview.line_endings())

        if oldview.encoding() not in ('Undefined', newview.encoding()):
            newview.set_encoding(oldview.encoding())

    # Never close a tab unless its text is safely in the destination window. This
    # keeps both tabs when each holds different unsaved changes to the same file.
    if get_content(newview) != content:
        sublime.status_message("Merge Windows: kept a tab it could not copy safely")
        return

    oldview.set_scratch(True)
    oldview.close()


def get_content(view):
    return view.substr(sublime.Region(0, view.size()))


class MergeWindowsSetContentCommand(sublime_plugin.TextCommand):
    def run(self, edit, content):
        # Unlike the "insert" command, this does not auto-indent the text
        self.view.replace(edit, sublime.Region(0, self.view.size()), content)
