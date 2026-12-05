# Brio Frontend

React + Vite, built as a PWA so it can be "installed" on shared site tablets.

## Setup

```bash
npm install
cp .env.example .env   # set VITE_API_BASE_URL to the site server's LAN address
npm run dev
```

`vite.config.js` sets `server.host: true` so other devices on the site WiFi
can reach the dev server during testing (visit `http://<your-laptop-ip>:5173`).

## Structure

```
src/
  api/client.js     axios instance — points at the local site server, not the cloud
  pages/            one file per screen (Login, Dashboard, NewTicket, NewExpense)
  components/       shared UI pieces (empty for now)
  App.jsx           routes
  main.jsx          entrypoint
```

Pages are intentionally minimal stubs — wire up real vehicle/material/entity
pickers and validation as the backend endpoints firm up.
