####################################################################################################
#
# InSpice - A Spice Package for Python
# Copyright (C) 2025 Innovoltive
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.
#
####################################################################################################

"""This module implements the VACASK simulator interface."""

####################################################################################################

import logging

####################################################################################################

from ..Simulator import Simulator
from .Server import VacaskServer
from .Simulation import VacaskSimulation

####################################################################################################

_module_logger = logging.getLogger(__name__)

####################################################################################################

class VacaskSimulator(Simulator):

    _logger = _module_logger.getChild('VacaskSimulator')

    SIMULATOR = 'vacask'

    ##############################################

    def __init__(self, **kwargs):
        vacask_command = kwargs.get('vacask_command', None)
        osdi_path = kwargs.get('osdi_path', None)
        self._vacask_server = VacaskServer(vacask_command=vacask_command, osdi_path=osdi_path)

    ##############################################

    @property
    def version(self):
        return ''

    ##############################################

    @property
    def osdi_path(self):
        return self._vacask_server.osdi_path

    ##############################################

    def simulation(self, circuit, **kwargs):
        return VacaskSimulation(self, circuit, **kwargs)

    ##############################################

    @staticmethod
    def _raw_analyses(simulation):
        """Analyses VACASK writes a raw file for, keyed by analysis name, in insertion order."""
        return {
            analysis.analysis_name: analysis
            for analysis in simulation._analyses.values()
            if analysis._DEFAULT_NAME is not None
        }

    ##############################################

    def run(self, simulation, *args, **kwargs):
        # Return the result of the most recently registered analysis: analyses are kept in call
        # order, so it is the last one that VACASK writes out
        analyses = self._raw_analyses(simulation)
        if analyses:
            name, analysis_parameters = list(analyses.items())[-1]
            raw_filename = name + '.raw'
            raw_file = self._vacask_server(
                simulation, raw_files={raw_filename: analysis_parameters})[raw_filename]
        else:
            raw_file = next(iter(self._vacask_server(simulation).values()))
        return raw_file.to_analysis()

    ##############################################

    def run_analyses(self, simulation, *args, **kwargs):
        """Run all analyses in one VACASK invocation; return {analysis_name: analysis}."""
        analyses = self._raw_analyses(simulation)
        if not analyses:
            raise ValueError("Simulation has no analyses to run")
        # Each analysis writes <analysis_name>.raw, so the names must be distinct. Unnamed analyses
        # use a per-type default (e.g. dc1), which a user-given name may duplicate.
        names = [a.analysis_name for a in simulation._analyses.values() if a._DEFAULT_NAME is not None]
        duplicates = sorted({name for name in names if names.count(name) > 1})
        if duplicates:
            raise ValueError(
                f"Analyses share raw file name(s) {duplicates}: a user-given analysis_name matches "
                "the default name of an unnamed analysis")
        raw_files = self._vacask_server(
            simulation, raw_files={name + '.raw': analysis for name, analysis in analyses.items()})
        return {name: raw_files[name + '.raw'].to_analysis() for name in analyses}
