---
title: "Error Message Design: 52 Real Examples Compared"
description: "We compared 52 errors from 25 products. See what a good error message says, where to put it, what to keep on screen, and tested form code to start from."
author: "TastefulKit"
date: 2027-01-01
draft: false
related:
  - design-references-ai-coding-agents
  - best-react-ui-libraries
  - cta-section-design
---

A good error message says what is wrong and what to do next, in words, close to the problem. It keeps what the person typed, and it goes away once the problem is fixed.

To see how real interfaces handle this, we opened every error screen published in the [TastefulKit library](/flows/?view=screens&state=error), our own product, on January 1, 2027. After we merged repeats and left out our own site, 77 screenshots showed 52 different errors from 25 products. The counts show what is common. The advice is our judgment, backed by the public guidance we link to.

## What 52 error messages show

| What we checked | Errors |
| --- | --- |
| Message sits beside the field, row or item | 33 of 52 |
| Message is a banner or panel in the same view | 7 of 52 |
| Message is only in a pop-up or dialog | 4 of 52 |
| Message sits below the form's button | 3 of 52 |
| The whole page is about the problem | 3 of 52 |
| The field is marked, but there is no message | 2 of 52 |

Placement is mostly fine. The wording is where products differ. In 24 of the 52 errors, the product refused something the person had already typed, pasted, picked or uploaded:

| What the message does | Errors |
| --- | --- |
| Says what is accepted, offers a fix or suggests what to try | 13 of 24 |
| Only says that something is wrong | 9 of 24 |
| Shows no words at all | 2 of 24 |

**How to read these numbers.** This is a hand-picked library, not a random sample of the web. Eleven of the 25 products are component kits or demo templates, and they supply 34 of the 52 errors. Demo screens are often made to look their best, so shipped products may differ. The screenshots were taken between December 19, 2026 and January 1, 2027. We sorted each error from still images, and some could be sorted another way. Nothing here measures which message helps people finish faster.

## One common mistake, six responses

Six products in the set refuse a badly written email address. They show the whole range:

| What the product says | What else it does |
| --- | --- |
| Nothing ([Easy!Appointments](/designs/b6521725-78e8-4291-99b7-72eb222d69bf/)) | Red border and an icon |
| "Invalid email address" ([Shadcn Admin](/designs/6c3eba85-d2fb-4a04-ab6e-d05a978c9e55/)) | Keeps the address |
| "Not an email" ([AuthUI](/designs/0394d4e2-168c-4ae0-af79-ca54cc1c773e/)) | Labels each bad entry in a pasted list |
| "Not an email address" ([Some UIUX](/designs/60b37e13-5240-4ac1-b1a5-b1e11d174abc/)) | Quotes the bad value and puts a field for the correction below it |
| "Not an email address." ([Modulane](/designs/006d70a0-82e8-45cd-9670-6c72c8937e13/)) | Offers to change a comma to a dot |
| "Enter their full email, like lin@example.com." ([Acme starter](/designs/f8c1397b-1d0e-4e84-a2c2-ce5056f79451/)) | Shows an empty field |

Acme's sentence is the best of the six, because it shows what a correct answer looks like. But the recorded step was to type `lin@example`, and the screenshot shows an empty field. The person gets good advice and has to type the address again.

Modulane does the most work. It recognizes the typo and offers a **Fix** button, so nobody has to find the comma. Other bad entries in the same file, such as "ask Ben", still need a person.

## Say what is wrong, then what to do

The W3C makes the same distinction. "Email is not valid" [identifies the error](https://www.w3.org/WAI/WCAG22/Understanding/error-identification.html), which is the basic requirement. "Please provide a valid email address in the format name@domain.com" also [suggests how to fix it](https://www.w3.org/WAI/WCAG22/Understanding/error-suggestion.html), which is a separate requirement at a higher level.

These messages do both:

- [devl's schedule form](/designs/73a09261-83ef-4b47-8a58-f9b90ad1a1b5/): "Day must be 1–31; 45 is out of range."
- [AuthUI's billing form](/designs/5e603534-b42b-443d-9f1e-1d627710dc1c/): "German VAT numbers are DE followed by 9 digits." A counter adds "5 of 9 digits".
- [devl's upload list](/designs/df5157ee-d6c0-4893-8add-1e1e7730157e/): "Too large (18 MB, max 10 MB)", with a **Choose a smaller file** button.
- [DressCode UI's plan picker](/designs/c95c16a4-6e64-40eb-aeaa-8c465fb8f437/): "Pro has 1 seat. Remove 3 members from your team first."

Each one gives the limit or the format, so the person knows what to change.

Not every error needs a second sentence. "Priya Nair is already on the team" from [DressCode UI](/designs/4f41b514-226c-4acb-848d-edb128589402/) only states the problem, but the next step is clear. Add advice when a reader could reasonably ask "so what do I do?"

### Rewrite the messages your code gives you

Some messages read as if they came straight from a browser, a validation library or a database. The right column is our suggestion:

| What the screen says | What it could say |
| --- | --- |
| Invalid option: expected one of "light"\|"dark" ([Shadcn Admin](/designs/0efc041c-2aba-413c-b615-d6046c3ca640/)) | Choose a light or dark theme. |
| Missing required meta field: Caption. ([Uppy](/designs/840fe03e-3ee5-45a8-b91f-d6770934ca98/)) | Add a caption to this photo. |
| Please fill out this field. ([listmonk](/designs/8cd291c9-4fde-4023-8685-5557e614886c/)) | Enter a campaign name. |
| Name cannot be blank. ([Actual Budget](/designs/b1ab7f84-8abf-4bff-9e38-2bb56296b3d1/)) | Enter a name for the account. |
| Couldn't locate 'Kinderdijk mills 99'. ([OpenStreetMap](/designs/3cd2407b-4b32-42e5-8d48-4073f05c9025/)) | We couldn't find "Kinderdijk mills 99". Check the spelling or try the town name. |

For an empty field, an instruction usually reads better than a complaint. [Some UIUX](/designs/4a6bc47a-495f-484b-ba1d-dded91390478/) says "Give the file a name." [Honest UI](/designs/f4f03f8a-3109-48a7-b245-bce25985cbea/) goes further with "Name the key after the tool that will use it", which also helps you choose a good name.

The UK government's design system has a useful list of [words to leave out](https://design-system.service.gov.uk/components/error-message/#be-clear-and-concise). It includes "please", because it implies a choice, and "valid" and "invalid", because they add nothing.

Technical audiences can take more detail. When [Excalidraw](/designs/89935d3b-4055-4e6d-9284-3ab14bd9ab12/) cannot read diagram code, it shows the raw parser output. It also lists a likely cause in plain words, unbalanced square brackets, and offers an automatic fix. That second part matters here: the message points near line 5, but the missing bracket is on line 4.

## Put the message where the person is looking

Beside the field is the right default. Three details are easy to miss.

**Don't put it under the button.** [Hairline UI](/designs/cc6ceb09-1d60-4b9c-ad17-76ca340122cb/), DressCode UI and Acme's project form each show a field's error below the button. A red border shows which field is wrong, but the words are separated from it. The more fields a form has, the harder that link is to see.

**Check what opens over it.** In [Shadcn Admin's invite form](/designs/3c558b56-29f2-45dd-8944-2f762ea60b79/), "Role is required" sits below the role menu. Open the menu to fix the problem, and the list covers the message. GOV.UK puts the message above the field instead, after the label and hint.

**Don't let a pop-up be the only message.** In [Actual Budget](/designs/2a9c604f-5be8-464f-8fc0-01533dcd8d04/), "Account is a required field" appears in the bottom corner, far from the empty cell in the table. The app does open that cell's menu, which helps. On a large screen, though, the explanation and the problem are far apart.

Long forms also need a summary. GOV.UK shows [a list of errors at the top of the page](https://design-system.service.gov.uk/components/error-summary/), links each one to its field and moves keyboard focus there, even if there is only one error.

## Use words as well as color

Two products in the set mark a rejected value with color or an icon and no text. In the [Easy!Appointments booking form](/designs/b6521725-78e8-4291-99b7-72eb222d69bf/), `mara@example` has a red border and a warning icon, and the visitor has to guess why. In [KeeWeb](/designs/427651c6-8b5b-4d7e-9e5d-68b41f13503a/), a wrong password turns the field red.

A third hides its explanation until you point at the cell. [React Spreadsheet Import](/designs/6220c5b7-f309-48d0-9ee0-1596f9143204/) tints errors pink and warnings amber. The reason, such as "Age must be a number", [appears in a tooltip](/designs/58ea8caf-5853-4840-9293-83e4f865f071/) when the pointer is over the cell. We have 15 screenshots of that table, and 13 show no explanation. All eight phone screenshots are among them.

WCAG asks for the error to be [described in text](https://www.w3.org/WAI/WCAG22/Understanding/error-identification.html), not only by color. Keep the red border, and add the sentence.

## Keep what the person typed

In 20 of the 24 refused entries, the original value stays on screen. With visible text, that lets people change one character instead of starting over. GOV.UK gives the same advice: [do not clear any fields](https://design-system.service.gov.uk/components/error-message/), right or wrong.

The four exceptions are worth a look:

- **Acme** shows an empty email field, as described above.
- [Uppy](/designs/a3bf3b99-5c28-456f-82a3-6e5e36c73bee/) leaves rejected files out of the list. One message names the photo that was too large. The other says "You can only upload: image/\*, video/\*" without naming the file.
- **React Spreadsheet Import** [clears an earlier column match](/designs/48a701d0-5ca2-4ff5-9f61-3f88ba886e7a/) when you pick the same one twice. A notice says so, in the corner.
- [devl's two-step setup](/designs/44e2db99-82ab-4a30-a960-16c7d3fefeb5/) empties the code boxes. This one makes sense, because the code changes every 30 seconds, and the message says "Try the newest one from your app."

## Remove the message when it stops being true

A screenshot shows one moment, but some of these screens belong to recorded journeys, so we can see what happens next.

In [Actual Budget on a phone](/designs/3ff2912f-81c9-4a96-952a-c647e9cf22ff/), the name field contains "Checking" and the line below still says "Name cannot be blank." It stays until you submit again. [Shadcn Admin](/designs/66484608-b955-49d2-b844-e0731c90ce69/) clears each message as its field is completed, so the only red left is the work that remains.

Be slower to show an error than to remove one. GOV.UK recommends [waiting until the person submits](https://design-system.service.gov.uk/patterns/validation/), because checking a field too early interrupts people who are still typing. Nielsen Norman Group agrees, but [makes an exception](https://www.nngroup.com/articles/error-message-guidelines/) for fields that people often get wrong the first time. The VAT number above is a fair example.

## When the problem is not a refused entry

Another 11 of the 52 errors are not about an empty field or a refused entry. A payment fails, a limit is reached, or a link no longer works. "Check your input" is rarely enough here. Between them, the best of these messages answer three questions. Answer each one that applies:

| Question | Good answer in the library |
| --- | --- |
| Did anything change? | "We couldn't reach the billing service, so nothing changed." ([DressCode UI](/designs/2d88e164-95d2-4a87-8b95-0017f364ed6c/)) |
| Is my work safe? | "4 changes saved on this device. Retrying in 0:03" ([devl](/designs/d476a5d8-86ff-4792-be1c-7ea50e2da9e0/)) |
| What can I do now? | Raise the limit, inside the warning itself ([Some UIUX](/designs/f917ec41-dd18-47ea-add9-b1f1ec96ae14/)) |

If you don't know the cause, say what you do know. [Yopass](/designs/34abd30d-48a4-4ddc-87b4-354b38c85c12/) cannot tell why a secret link is empty, so it lists three reasons and says to ask the sender again. [Honest UI's invoice](/designs/d94c66b1-8242-40ff-a440-49474a89a119/) says "The bank declined it without a reason", then gives the date of the next attempt and a second way to pay.

Compare that with [Uptime Kuma's status page](/designs/591ce265-4db7-4565-9b67-c5a040ee59f3/) before anyone posts an incident. It says "Partially Degraded Service" and nothing about the cause or what customers should do. If you run a status page, write that sentence yourself.

Sign-in is the exception to being specific. OWASP recommends [one generic message](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html#authentication-and-error-messages) for a wrong password, an unknown account or a locked one, so an attacker cannot find out which accounts exist.

## When there are many errors at once

File imports can produce dozens of errors. The best screens in the set reduce the number of decisions:

- **Group by cause.** Some UIUX found "Tradeshow" in 17 rows. [One menu and one button](/designs/60b37e13-5240-4ac1-b1a5-b1e11d174abc/) correct all of them.
- **Offer the likely fix.** [Modulane](/designs/006d70a0-82e8-45cd-9670-6c72c8937e13/) has 43 rows to check and offers corrections for 39 of them, showing the old and new values first.
- **Filter to what blocks.** React Spreadsheet Import can [show only the rows with errors](/designs/29c4d7ff-371f-486a-ac1d-0b54af8eaff0/). Rows with only a warning drop out of the list.

Also check your button text. In [Actual Budget's import](/designs/ece7f091-7004-4e1f-aa2e-f9fe6df2982d/), one row has the date "Invalid", and the button still offers to "Import 3 transactions".

## Start from this HTML, CSS and JavaScript

This form shows an error after submit, keeps the value, moves focus to the field and removes the message when it is no longer true.

```html
<form class="invite" action="/invites/" method="post" novalidate>
  <h2>Invite a teammate</h2>
  <div class="field">
    <label for="email">Teammate's email</label>
    <div role="alert">
      <p class="error" id="email-error" hidden></p>
    </div>
    <input id="email" name="email" type="email" aria-describedby="email-error">
  </div>
  <button>Send invitation</button>
</form>
```

```css
.invite { max-width: 28rem; color: #1b1f27; overflow-wrap: anywhere; }
.field { margin: 1rem 0; }
.field label { display: block; font-weight: 600; }
.field input {
  box-sizing: border-box;
  width: 100%;
  margin-top: 0.375rem;
  padding: 0.625rem 0.75rem;
  border: 1px solid #6b7280;
  border-radius: 0.375rem;
  background: #fff;
  color: inherit;
  font: inherit;
}
.field input[aria-invalid="true"] { border: 2px solid #b42318; }
.field input:focus-visible { outline: 3px solid #1d4ed8; outline-offset: 2px; }
.field .error { margin: 0.25rem 0 0; color: #b42318; }
```

```js
const form = document.querySelector(".invite");
const email = form.elements.email;
const error = document.getElementById("email-error");

function findProblem() {
  const value = email.value.trim();
  if (!value) return "Enter your teammate's email address.";
  if (!/^[^\s@,]+@[^\s@,]+\.[^\s@,]+$/.test(value)) {
    return "Enter a full email address, like ana@example.com.";
  }
  return "";
}

function showProblem(message) {
  error.textContent = message;
  error.hidden = !message;
  email.setAttribute("aria-invalid", String(Boolean(message)));
}

form.addEventListener("submit", (event) => {
  const message = findProblem();
  showProblem(message);
  if (message) {
    event.preventDefault();
    email.focus();
  }
});

// While the person types, remove a message that is no longer true.
// Wait for the next submit before showing a new one.
email.addEventListener("input", () => {
  if (!error.hidden && findProblem() !== error.textContent) showProblem("");
});
```

Four parts do the work:

- `novalidate` turns off the browser's own error bubbles. The W3C notes that these [may disappear, may not grow with page zoom and show one error at a time](https://www.w3.org/WAI/WCAG22/Understanding/error-identification.html). Our own [reference brief builder](/designs/a5c49662-1c85-4622-876f-590b3a97031b/) still uses them, so this is advice for us too.
- `aria-describedby` connects the message to the field, and `aria-invalid` marks the field as wrong.
- `role="alert"` asks screen readers to [read a new message aloud](https://www.w3.org/WAI/WCAG22/Techniques/aria/ARIA19). Moving focus is not enough, because a person who presses Enter in the field is already there.
- The message sits above the input, where a menu or a phone keyboard is less likely to cover it.

The email check is deliberately simple. It catches `lin@example` and `leo@example,com`, but it cannot tell you whether an address exists. Check again on the server, and send problems such as "ana@example.com is already on the team" back to the same place. With several fields, check them all on submit and move focus to the first one with a problem.

We tested this code in Chromium 161. We submitted it empty, with four badly written addresses and with a good one. Each rejected value stayed in the field, and the browser reported the message as the field's description. Nothing overflowed at 320px, 390px, 768px or 1440px, even with a very long label and message. The error text has a contrast ratio of 6.57:1 on white. We did not test with a screen reader.

If you use a component library, check what it does for you. We [saved an invalid email in eight React libraries](/blog/best-react-ui-libraries/#what-happened-when-we-saved-an-invalid-email), and every one needed at least one fix.

## Give your coding agent an error brief

Ask an agent for "a form with validation" and it has to guess the rules, the wording and the failures. List them:

```text
Add error handling to [form or screen].

For each field: what is required, what is accepted, and the limit.
Messages to write: empty, wrong format, too long, already used.
Failures that are not the user's fault: [network, payment, permission].
For those, say whether anything changed and what the user can do.

Wording: say what is wrong and what to do. Name the field.
No "invalid", no error codes, no text from the validation library.
If you do not know a limit or a rule, ask me. Do not invent one.

Behavior: check on submit. Keep every value the user typed.
Put the message next to its field. Move focus to the first error.
Remove a message as soon as it is no longer true.

Reference: [URL]. Borrow [one decision]. Do not copy its text or branding.

Check at 390px: submit empty, submit one wrong value, correct it,
then submit with the network off. Show me a screenshot of each.
```

To choose a reference, [browse the error screens](/flows/?view=screens&state=error) without an account. If your agent supports MCP, connect it to the [TastefulKit server](/docs/api-reference/mcp/) with a free account and API key, then have it call `search_product_screens` with `state="error"`. Add a keyword such as `upload` or `invite` to narrow the results. Our guide to [design references for coding agents](/blog/design-references-ai-coding-agents/) covers the rest of the handoff.

## Common questions

### What should an error message say?

Say what is wrong and what to do about it. Include the limit or an example if there is one: "Day must be 1–31; 45 is out of range." If the next step is obvious, one short sentence is enough.

### Where should a form error message go?

Next to the field it describes. On a long form, add a summary at the top that links to each problem. Avoid a pop-up as the only message, because it can disappear or sit far from the field.

### Do error messages have to be red?

No, but red is what people expect. What matters more is that the message is readable text. Normal-size text needs a [contrast ratio of at least 4.5:1](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html) to meet WCAG AA.

### Should the submit button be disabled until the form is correct?

We would leave it active in most forms, because pressing it is how people find out what is missing. Disable it when the reason is already on screen, as in DressCode UI's plan picker, where the message explains why Pro cannot be chosen.
