# indimask for Chrome

Masks Aadhaar, PAN, GSTIN, UPI, bank and other Indian personal data before it reaches ChatGPT,
Claude, Gemini or Copilot, and shows your real values again in the replies, on your screen
only.

## What it does

- **Paste:** when you paste text into the prompt box, personal data is replaced with tokens
  such as `[PAN_1]` before it lands in the box. A small notice says what was masked.
- **Send:** if you typed personal data yourself, pressing Enter or the send button masks the
  prompt and stops that one send, so you can look at the masked text and send again.
- **Replies:** tokens in the model's answer are shown as your real values, highlighted so you
  can tell they were restored locally. The page and the AI provider still only have tokens.
- The popup turns it on or off globally or per site, chooses which data types to mask, and
  clears the remembered values for a site.

Supported sites: chatgpt.com, chat.openai.com, claude.ai, gemini.google.com,
copilot.microsoft.com.

## Privacy

- No network access at all: the extension's content security policy blocks every connection,
  and there is no analytics or telemetry.
- Masked values are kept in `chrome.storage.session`, which lives in memory and is cleared when
  the browser closes. One set per site; "Forget masked values for this site" clears it at once.
- `chrome.storage.local` holds only your settings and a count of masked items by type, never
  the values.
- Permissions: `storage` for the above, `activeTab` so the popup can show which site you are
  on. Content scripts run only on the five sites listed.

## Limits

- It masks what goes through the prompt box. Files you upload, voice input and text you type
  into other parts of a site are not covered.
- If a site changes its editor, paste masking keeps working but the send check may need an
  update; the send check is a safety net, not a guarantee.
- Detection is the same as the `indimask` library: checksums, patterns and context, not a
  language model. A bare first name with no label or relation is not detected.

## Build and install

```bash
cd js
npm ci
npm run build                                     # core, then packages/extension/dist
npm run zip -w indimask-extension                 # Chrome Web Store upload
```

Load it unpacked: open `chrome://extensions`, turn on Developer mode, choose **Load unpacked**
and select `js/packages/extension/dist`.

## Development

```bash
npm test -w indimask-extension        # DOM logic, run under happy-dom
npm run typecheck -w indimask-extension
```

`src/core.ts` and `src/settings.ts` hold all logic that can be tested without Chrome;
`src/content.ts`, `src/popup.ts` and `src/background.ts` are thin wiring around them.
