## Why
The visit status does not reflect what happened on the visit (observed in the code): `enter-duty-results` marks a visit `completed` as soon as no stored result is `not_done`, even if only some duties were recorded; the result `status` is accepted as any string; sending results again creates duplicate `DutyResult` rows; the Celery task marks a visit `missed` right after its start time; and `in_progress` and `canceled` are never set.

## What Changes
- The duty result `status` accepts only `done` or `not_done`; any other value is rejected with HTTP 400.
- Sending a result for a duty that already has one updates that result instead of creating a new one.
- After results are recorded the visit becomes `completed` only when every duty of the visit has a `done` result; otherwise it becomes `in_progress`.
- Results can be recorded only while the visit is `scheduled` or `in_progress`; `completed`, `canceled` and `missed` are final.
- New caregiver action `POST /visits/<id>/cancel/` sets `canceled` on a `scheduled` or `in_progress` visit.
- The background job marks a `scheduled` visit `missed` only after its end time has passed; `in_progress` visits are never marked missed.
- Allowed status transitions are defined in one place in the code and described in the app README.

## Capabilities
### New Capabilities
- `duty-results`: how a caregiver records duty results for a visit: allowed values, repeated submission and its effect on the visit status.
- `visit-status`: the visit status lifecycle: allowed transitions, cancelling a visit and the background job that marks visits missed.

## Impact
`careshift_app/visit/` (serializers, views, tasks, new status-transition module), `careshift_app/tests/`, `careshift_app/Readme.md`, root `Readme.md` (How it works). No migrations: the model fields already declare the choices. The API gets one new endpoint (`cancel`). Re-sending results for a `completed`, `canceled` or `missed` visit, which used to work, now returns 400.
