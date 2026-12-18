"""Electrical Utilities page: engineering calculators + signal reference."""

from __future__ import annotations

from PyQt6.QtWidgets import QTabWidget, QTextBrowser, QVBoxLayout, QWidget

from afet.application.electrical_calcs import ELECTRICAL_CALCULATORS
from afet.ui.widgets.calculator import CalculatorPanel
from afet.ui.widgets.common import SectionHeader

SIGNAL_REFERENCE_HTML = """
<h3>NPN / PNP Signal Reference</h3>
<table cellpadding="6" border="1" cellspacing="0">
<tr><th></th><th>NPN (sinking)</th><th>PNP (sourcing)</th></tr>
<tr><td><b>Output type</b></td><td>Switches the 0 V side</td><td>Switches the +24 V side</td></tr>
<tr><td><b>Load connection</b></td><td>Load between +24 V and sensor output</td><td>Load between sensor output and 0 V</td></tr>
<tr><td><b>PLC input</b></td><td>Sink input (common = +24 V)</td><td>Source input (common = 0 V)</td></tr>
<tr><td><b>Active state</b></td><td>Output pulled to 0 V</td><td>Output pulled to +24 V</td></tr>
</table>
<p><b>Rule of thumb:</b> match the sensor output type to the PLC input type. Mixing NPN sensors
with source-only inputs (or PNP with sink-only inputs) gives inverted or missing signals.</p>

<h3>Sensor Wiring Reference</h3>
<ul>
<li><b>3-wire PNP sensor:</b> brown = +24 V, blue = 0 V, black = signal output.</li>
<li><b>3-wire NPN sensor:</b> brown = +24 V, blue = 0 V, black = signal output (switches to 0 V).</li>
<li><b>2-wire sensor:</b> wired in series with the load; leakage current can keep inputs on.</li>
<li><b>Analog 4–20 mA:</b> 2-wire loop powered by the PLC/AI card; 3/4-wire has separate supply.</li>
<li><b>Analog 0–10 V:</b> 3-wire (supply, 0 V, signal); keep cable runs short and shielded.</li>
<li><b>Shielding:</b> connect the shield at one end only (usually the cabinet/PE side).</li>
</ul>
<p><b>Note:</b> always verify wiring against the device datasheet and the machine's electrical drawing.</p>
"""


class ElectricalPage(QWidget):
    """Electrical engineering calculators and signal references."""

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        layout.addWidget(
            SectionHeader(
                "Electrical Utilities",
                "Reference calculators with formula, validation and warnings — verify designs against datasheets and standards",
            )
        )

        tabs = QTabWidget()
        self._panel = CalculatorPanel(ELECTRICAL_CALCULATORS)
        tabs.addTab(self._panel, "Calculators")

        reference = QTextBrowser()
        reference.setHtml(SIGNAL_REFERENCE_HTML)
        tabs.addTab(reference, "NPN/PNP & Wiring Reference")
        layout.addWidget(tabs, 1)
