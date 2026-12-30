# NITW Hostel Complaints

Report what is broken in two NIT Warangal hostels, **1.8K (Ramappa)** and **Mega (Kakatiya)**, upvote what matters, and follow each
complaint until residents confirm the fix.

> A student project, not an official NITW service.

[![Walkthrough: turning the 3D building and opening a floor](docs/media/demo.webp)](docs/media/demo.mp4)

[Watch the 28-second walkthrough](docs/media/demo.mp4). All screens show made-up sample data.

## What it does

- **One feed per hostel**, sorted by Hot, New or Top. One upvote per resident.
- **Quick reports:** a photo, a place from short lists, a few details.
- **3D building:** open any floor to see its rooms, washrooms, coolers and lifts, with open complaints marked.
- **Deadlines:** each complaint has one, and late ones escalate from the caretaker to the warden, then the chief warden.
- **Residents confirm repairs:** two confirmations verify a fix; two "still broken" reports reopen it.
- **Staff tools:** a work queue, duplicate merging, room moves and hostel-wide metrics.

| Feed | A floor cut open |
|---|---|
| ![Complaint feed](docs/media/feed.webp) | ![One floor in 3D](docs/media/building-floor.webp) |
| **Report a problem** | **Metrics** |
| ![Choosing a place in a report](docs/media/report.webp) | ![Hostel metrics](docs/media/metrics.webp) |

<details>
<summary>More: the whole building, and the feed on a phone</summary>

![Whole building in 3D](docs/media/building-3d.webp)

<img src="docs/media/mobile-feed.webp" alt="Feed on a phone" width="300">

</details>

## Privacy

- Nothing is readable without signing in, and residents see only their own hostel.
- Other residents never see the room number on a bedroom complaint, only the zone or block and the floor.
- Shared-place complaints can be anonymous. Bedroom complaints cannot, because the room would give the reporter away.
- Anyone can delete their account in the app. Their reports stay without their name.
- Faces are blurred on the device where they are detected, and reporters check each photo before sending.

Details and known limits: [`SECURITY.md`](SECURITY.md).

## Try it

Needs Node 22.12+ and pnpm. Everything runs on your computer with sample data.

```bash
git clone https://github.com/Akashvxrma/nitw-complaints-app.git
cd nitw-complaints-app
pnpm install
pnpm demo         # http://localhost:5173
```

The sign-in page lets you try each role: student, caretaker, warden and admin. `pnpm demo:fresh` starts over with new sample data.

To work on the code, follow the setup in [`CONTRIBUTING.md`](CONTRIBUTING.md).

## The buildings

| 1.8K (Ramappa) | Mega (Kakatiya) |
|---|---|
| ![1.8K from the south](blender/previews/k18-south.webp) | ![Mega from the west](blender/previews/mega-west.webp) |
| ![A 1.8K floor](blender/previews/k18-plan-2-all.webp) | ![A Mega floor](blender/previews/mega-plan-0-all.webp) |

Floors, room totals and lifts are official figures. **Room positions, washroom positions and number ranges are assumed**, because no floor
plan is public. Outlines © OpenStreetMap contributors (ODbL).

## Stack and docs

| Part | Built with |
|---|---|
| `apps/web` | React, Vite, TanStack Router and Query, three.js |
| `apps/api` | Hono on Cloudflare Workers, D1, R2 |
| `packages/shared` | Zod schemas, types and the hostel registry |
| `blender` | Python scripts that build the 3D models from the registry |

[Architecture and rules](docs/architecture.md) · [API contract](docs/api-contract.md) · [Code map](docs/project-map.md) · [Deploying](docs/deploy.md) ·
[Building sources](docs/hostel-research.md) · [3D models](blender/README.md)

## Before real students use it

[`docs/deploy.md`](docs/deploy.md) takes it online step by step and ends with the checks that need people: the hostel office must confirm
door numbers, beds and contacts. The contacts come from public NITW pages ([`docs/contact-sources.md`](docs/contact-sources.md)).

## Contributing and license

Pull requests are welcome: see [`CONTRIBUTING.md`](CONTRIBUTING.md). Code is under the [MIT License](LICENSE).
