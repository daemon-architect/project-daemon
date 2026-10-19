# Phoenix R47: older-browser sign-in compatibility

The shared API client previously called `AbortSignal.timeout(15000)` before every fetch. That API is unavailable in Safari versions before 16. The browser threw before submitting the password, and the sign-in form converted every exception into a generic password/account message. [Browser compatibility evidence](https://github.com/mdn/browser-compat-data/blob/main/api/AbortSignal.json).

R47 uses `AbortController` and a cleared timer instead. Passwords remain case-sensitive and unchanged; session cookies, request-origin validation, HTTPS and rate limits are preserved. Login failures distinguish rejected credentials, rate limits, request rejection, timeout and connectivity failures. Expired sessions on other endpoints still raise `SessionExpired`.

## Implementation

[api.js](api.js) is the complete deployed API client. [request.js](request.js) isolates the replacement request function for review. The call remains:

```js
await request('login', {
  method: 'POST',
  headers: {'Content-Type': 'application/json', 'X-Phoenix-Operation': '1'},
  body: JSON.stringify({username: 'admin', password: enteredPassword})
});
```

Never log the body, password, response cookies or authentication configuration. The sign-in handler displays `error.message` from the controlled client error mapping. Server authorization is unchanged.

## Deployment and dependencies

This is an integration into the retained R46 frontend, not a clean Phoenix installation. On the controller, copy the existing release into a new staging directory, replace `api.js` with this reviewed module, update the command module's API import cache token, and update the sign-in catch handler to display the controlled error message. Update the frontend version, release history, API release metadata and fingerprint manifest together before atomically switching the existing web symlink. R47 uses cache token `R47`; the retained R46 directory is the frontend rollback target. No API/service restart is required.

Do not replace the entire production command module with a historical local snapshot. Its current operational controls must remain intact. Full application build-source separation remains pending in the implementation tracker.

## Validation

[Acceptance receipt](../../evidence/2026-10-18-browser-login.json): browser test disabled `AbortSignal.timeout` before page scripts ran. Before the fix, zero login requests were sent and the generic failure appeared. After the fix, the saved credential authenticated successfully, a protected endpoint returned 200, and tablet layout had no horizontal overflow. All 39 deployed manifest hashes matched. This is a compatibility-feature simulation in an available browser, not proof of physical-device acceptance or a complete old-Safari test.

To reproduce the compatibility condition in an existing Playwright test context before navigation:

```python
await page.add_init_script("Object.defineProperty(AbortSignal, 'timeout', {value: undefined, configurable: true});")
```

Use protected local credential intake; never hard-code a real password into a test, command history or repository. Verify both absence of the old pre-fetch exception and successful authorization. Keep a real-device acceptance check separate.
