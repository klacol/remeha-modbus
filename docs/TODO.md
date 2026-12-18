# ToDo list – remeha_modbus

## Tasks

- [x] **1. Analysis** – review of the library: architecture, register definitions, data flow and open issues. → [Result](analysis.md)
- [ ] **2. Test runs against the heating system** – test the library against the real heating system. Read-only first run and repeat with `pymodbus` 3.16.3 on 2026-12-18 succeeded; write test and further runs open.
- [ ] **3. Bumps** – update versions and dependencies. `pymodbus` raised from `>=3.6` to `>=3.16.3,<4` on 2026-12-18 (latest stable version, upper bound for v4); other bumps open.
- [ ] **4. Move to uv** – switch project and dependency management to uv.
- [ ] **5. Expand test coverage** – close gaps in the tests.
- [ ] **6. Verify sensor correctness** – compare sensor values and definitions against reality.
- [ ] **7. Review documentation for additional possible sensors** – check the GTW-08 parameter list for additional useful registers.
