# Security Rotation

No real third-party credentials were confirmed in the committed Git history.

The old committed env examples contained placeholder Firebase and Google variable names plus a
local Postgres development URL. Rotation is not required for those placeholder values.

If any untracked local `.env` value was ever copied into a public commit outside this repository
history, rotate it at the provider and replace it only in Vercel or Render environment variables.
