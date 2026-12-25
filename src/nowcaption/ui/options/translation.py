"""More options' Translation page: enable translation, choose its display and manage the model."""
from __future__ import annotations

import gi

gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Adw, Gtk

from ..weak import weakly
from .page import OptionsPage

DISPLAY_MODES = (('original', 'Original'), ('translation', 'Translation'), ('both', 'Both'))


class TranslationPage(OptionsPage):
    """The offline English-to-Ukrainian translation settings."""

    NAME, TITLE = 'translation', 'Translation'

    def __init__(self, app, chosen, on_change) -> None:
        super().__init__(app, chosen, on_change)
        settings = Adw.PreferencesGroup(title='Settings')
        self.enabled = Adw.SwitchRow(
            title='Enable translation',
            subtitle='Translate recognized English captions offline',
            active=app.settings.get('translation_enabled'),
        )
        self.enabled.connect('notify::active', weakly(self.on_enabled))
        settings.add(self.enabled)
        settings.add(Adw.ActionRow(title='Source language', subtitle='English'))
        settings.add(Adw.ActionRow(title='Target language', subtitle='Ukrainian'))
        settings.add(Adw.ActionRow(title='Translation engine', subtitle='Argos Translate'))
        self.mode = Adw.ComboRow(title='Display mode')
        self.mode.set_model(Gtk.StringList.new([title for _, title in DISPLAY_MODES]))
        selected = [value for value, _ in DISPLAY_MODES].index(
            app.settings.get('translation_display_mode')
        )
        self.mode.set_selected(selected)
        self.mode.connect('notify::selected', weakly(self.on_mode))
        settings.add(self.mode)
        self.add(settings)

        model = Adw.PreferencesGroup(title='Language model')
        self.status = Adw.ActionRow(title='Status')
        self.status_label = Gtk.Label(xalign=0, wrap=True, selectable=True)
        self.status.add_suffix(self.status_label)
        model.add(self.status)
        self.download = Gtk.Button(label='Download', valign=Gtk.Align.CENTER)
        self.download.connect('clicked', weakly(self.on_download))
        self.remove = Gtk.Button(label='Remove', valign=Gtk.Align.CENTER)
        self.remove.connect('clicked', weakly(self.on_remove))
        buttons = Adw.ActionRow(title='English-to-Ukrainian package')
        buttons.add_suffix(self.download)
        buttons.add_suffix(self.remove)
        model.add(buttons)
        self.add(model)
        self.show_model_status(app.translation_model_status())

    def on_enabled(self, switch, pspec) -> None:
        self.app.set_translation_enabled(switch.get_active())

    def on_mode(self, row, pspec) -> None:
        selected = row.get_selected()
        if 0 <= selected < len(DISPLAY_MODES):
            self.app.set_translation_display_mode(DISPLAY_MODES[selected][0])

    def on_download(self, button) -> None:
        self.app.download_translation_model(weakly(self.show_model_status))

    def on_remove(self, button) -> None:
        self.app.remove_translation_model(weakly(self.show_model_status))

    def show_model_status(self, status) -> None:
        self.status_label.set_label(status.message)
        self.download.set_visible(not status.installed)
        self.download.set_sensitive(not status.busy)
        self.remove.set_visible(status.installed)
        self.remove.set_sensitive(not status.busy)
