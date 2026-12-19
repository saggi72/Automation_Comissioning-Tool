"""Performance benchmarks for the hierarchy snapshot (TD-009).

Verifies that loading the whole plant hierarchy uses a fixed number of
queries (one per table) instead of the per-parent N+1 pattern.
"""

from __future__ import annotations

import time

from sqlalchemy import event

from afet.domain.entities import Device


def _build_large_hierarchy(service, projects: int = 2, plants: int = 3, lines: int = 3,
                           machines: int = 3, stations: int = 3, devices: int = 3):
    """Create a hierarchy with many nodes to expose N+1 behavior."""
    for p in range(projects):
        project = service.create_project(f"Project {p}")
        for pl in range(plants):
            plant = service.create_plant(project.id, f"Plant {pl}")
            for li in range(lines):
                line = service.create_line(plant.id, f"Line {li}")
                for ma in range(machines):
                    machine = service.create_machine(line.id, f"Machine {ma}")
                    for st in range(stations):
                        station = service.create_station(machine.id, f"Station {st}")
                        for de in range(devices):
                            service.create_device(
                                Device(
                                    station_id=station.id,
                                    device_id=f"D{p}{pl}{li}{ma}{st}{de}",
                                    name=f"Device {de}",
                                )
                            )


def test_hierarchy_snapshot_uses_fixed_query_count(session_factory, service):
    """The snapshot must use exactly 6 queries regardless of tree size."""
    _build_large_hierarchy(service, projects=2, plants=2, lines=2, machines=2, stations=2, devices=2)

    query_count = 0

    def count_queries(conn, cursor, statement, parameters, context, executemany):
        nonlocal query_count
        query_count += 1

    engine = session_factory.kw["bind"]
    event.listen(engine, "before_cursor_execute", count_queries)
    try:
        snapshot = service.hierarchy_snapshot()
    finally:
        event.remove(engine, "before_cursor_execute", count_queries)

    assert len(snapshot.projects) == 2
    assert len(snapshot.devices) == 2 * 2 * 2 * 2 * 2 * 2
    assert query_count == 6  # one per table, no N+1


def test_hierarchy_snapshot_is_fast_for_medium_tree(session_factory, service):
    """A medium tree (hundreds of nodes) loads well under a second."""
    _build_large_hierarchy(service, projects=2, plants=3, lines=3, machines=3, stations=3, devices=3)
    started = time.perf_counter()
    snapshot = service.hierarchy_snapshot()
    elapsed = time.perf_counter() - started
    assert len(snapshot.devices) == 2 * 3 * 3 * 3 * 3 * 3
    assert elapsed < 1.0


def test_snapshot_contains_all_levels(session_factory, service):
    project = service.create_project("P")
    plant = service.create_plant(project.id, "PL")
    line = service.create_line(plant.id, "L")
    machine = service.create_machine(line.id, "M")
    station = service.create_station(machine.id, "S")
    service.create_device(Device(station_id=station.id, device_id="D1", name="Device 1"))

    snapshot = service.hierarchy_snapshot()
    assert [p.name for p in snapshot.projects] == ["P"]
    assert [p.name for p in snapshot.plants] == ["PL"]
    assert [row.name for row in snapshot.lines] == ["L"]
    assert [m.name for m in snapshot.machines] == ["M"]
    assert [s.name for s in snapshot.stations] == ["S"]
    assert [d.device_id for d in snapshot.devices] == ["D1"]
