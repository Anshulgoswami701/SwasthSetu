# SwasthSetu Improvement Roadmap

Ye roadmap current Phase 0–9 ke baad project ko ek polished, end-to-end
portfolio demo banane ke liye hai. Original [ROADMAP.md](ROADMAP.md) complete
rahega; is file ke phases alag hain aur unka numbering original phases ko
replace nahi karta.

## Kaam karne ka tareeqa

- Ek waqt me ek phase lo. Us phase ke acceptance checks pass hone ke baad hi
  agla phase start karo.
- Existing Flask, SQLAlchemy, MySQL, vanilla JavaScript aur pytest stack ko
  continue karo; bina zaroorat naya framework mat add karo.
- Real patient data use mat karo. Browser/demo testing ke liye synthetic
  accounts aur records use karo.
- Har medical/AI result informational hi rahe; diagnosis ya treatment advice
  nahi.

## Improvement Phase 1 — Product UX foundation

**Goal:** App ko first-time visitor aur logged-in user ke liye polished aur
samajhne layak banana.

**Initial screen/API audit**
- Public page par generic landing page aur login/patient registration modal hai.
- Patient login par abhi informational risk form hi visible hai; profile,
  reports, vitals aur appointments ke APIs available hain, par patient UI abhi
  un workflows ko expose nahi karta.
- Doctor workspace me aaj ke appointments aur assigned patient history hai.
- Admin workspace me activity metrics aur doctor verification hai.
- Is phase ka focus shared design, role-aware shell aur auth/status UX hai;
  patient records/appointment screens Phase 2–3 me aayengi.

**Work**
- [x] Existing pages ka short screen/API inventory banao; patient, doctor aur
  admin ke current journeys identify karo.
- [x] Shared visual style define karo: typography, colors, spacing, buttons,
  form fields, cards, status messages.
- [x] Landing page par product ka purpose aur patient/doctor/admin ke next
  steps clearly dikhao.
- [x] Login/logout ke baad role-based navigation aur consistent page shell
  banao.
- [x] Loading, empty, validation, success aur server-error states ko
  consistent rakho.

**Done when**
- [x] Patient, doctor aur admin ko apna role aur available next action clear ho.
- [x] Keyboard-only navigation, visible focus, labels aur readable contrast
  manually check ho.
- [x] 390px mobile, tablet aur desktop viewport par horizontal overflow na ho.
- [x] Existing auth/role tests pass hon.

**Verification**
- Browser me synthetic patient registration/login/logout, doctor pending-
  verification workspace, aur admin dashboard verify kiye.
- Skip link, visible keyboard focus, auth dialog focus/close/Escape, field
  labels, aur password-length hint check kiye.
- 320px, 390px, tablet, aur desktop widths par horizontal overflow nahi mila.
- Text/background contrast ratios: body 12.69:1, muted text 5.22:1,
  primary-button text 6.83:1; ye WCAG AA ke 4.5:1 normal-text target se upar
  hain.
- `pytest -q`: 48 passed; JavaScript syntax, Python compilation, aur
  `git diff --check` pass.

**Status:** Complete

## Improvement Phase 2 — Patient health-record portal

**Goal:** Patient apni health information dashboard se manage kar sake; ye
Phase 1 par depend karta hai.

**Work**
- [x] Patient profile aur family-member list/create/edit/delete screens banao.
- [x] Reports upload, list, detail, download aur delete flows banao; file type,
  size aur upload status clearly show karo.
- [x] Vitals add/list aur health timeline UI banao.
- [x] Family-member records ko correct subject ke saath show karo; account-owner
  aur family-member data mix na ho.
- [x] Existing APIs reuse karo; missing API mile to sirf required endpoint
  validation/authorization tests ke saath add karo.

**Done when**
- [x] Patient browser se profile/family, report aur vitals ke main flows
  end-to-end complete kar sake.
- [x] Failed upload, empty lists aur API errors ke accessible states hon.
- [x] Cross-patient/family ownership tests pass hon.
- [x] Uploaded real documents ya personal health data repo/demo fixtures me na
  hon.

**Verification**
- Browser me synthetic account se profile read/update, family create/edit,
  delete, reports upload/detail/download/delete, vitals aur timeline verify
  kiye. Family ke records linked hone par delete ko safe `409` response ke
  saath roka; bina linked records wala member delete hua.
- Patient aur family ke reports/vitals/timeline subject selector se alag
  verify kiye; invalid file type aur API error accessible alert me aaye.
- 320px, 390px, tablet (768px), aur desktop (1440px) par horizontal overflow
  nahi mila.
- Backend tests me patient-vs-family scoping aur linked-record deletion
  safeguards cover hain. `pytest -q`: 51 passed; JavaScript syntax, Python
  compilation, aur `git diff --check` pass.
- Sirf synthetic account aur synthetic report file use ki; real health
  information ya files add nahi kiye.

**Status:** Complete

## Improvement Phase 3 — Patient appointments and prescriptions

**Goal:** Patient doctor/slot dhoondh kar appointment manage kare aur
prescription status samajh sake.

**Work**
- [x] Verified doctors ko discover karne ka safe patient-facing API/UI banao;
  doctor IDs manually type karne ki zaroorat na ho.
- [x] Date ke hisaab se available slots dikhana aur appointment book karna.
- [x] Patient ke appointments list, cancel aur reschedule flows banao.
- [x] Prescriptions list/detail screen banao.
- [x] Extracted prescription drafts ko doctor-issued prescriptions se visually
  alag rakho; draft edit/review ko issued treatment na dikhana.

**Done when**
- [x] Patient sirf verified doctors ke available slots book kar sake.
- [x] Double booking, cancelled slots aur invalid reschedule ke responses UI me
  clearly handle hon.
- [x] Patient sirf apni appointments aur prescriptions dekh sake; API tests
  authorization verify karen.
- [x] Appointment aur prescription journeys mobile/desktop browser me manually
  check hon.

**Verification**
- API tests verified/active doctor discovery, patient-owned appointment and
  prescription scoping, and extracted-draft ownership/separation.
- Synthetic browser flow covered doctor search, slot booking, appointment list,
  reschedule, cancellation, prescription details, draft editing, and a
  competing-booking `409`; stale slots were removed and the API error shown.
- Browser had no uncaught JavaScript errors or horizontal overflow at 320px,
  390px, 768px, and 1440px. `pytest -q`: 54 passed; JavaScript syntax,
  Python compilation, and `git diff --check` pass.
- A synthetic prescription extraction request returned a provider-unavailable
  `502`; the UI surfaced the error. Successful extraction is covered with a
  mocked provider in API tests; live Gemini extraction still depends on a
  configured/available provider. Only synthetic data was used.

**Status:** Complete

## Improvement Phase 4 — Doctor and admin workflow polish

**Goal:** Clinic staff ke daily tasks ko current role-protected APIs ke saath
poora karna.

**Work**
- [x] Doctor dashboard se appointment detail aur assigned patient history
  dekhne ka clear flow banao.
- [x] Booked appointment ke context me e-prescription compose/issue karna aur
  issued prescriptions review karna.
- [x] Admin dashboard me doctor verification/revocation ko clear status,
  confirmation aur error feedback ke saath dikhana.
- [x] Empty schedule, unverified doctor, missing history aur API failure states
  polish karo.
- [x] Risk score ko clinical alert/diagnosis ki tarah present na karo; current
  patient-only informational use ko maintain karo.

**Done when**
- [x] Doctor sirf apne assigned appointment ke patient history/prescription
  actions access kar sake.
- [x] Unverified doctor ko restricted actions ka clear pending state mile.
- [x] Admin verification action ke baad UI state backend se refresh ho.
- [x] Patient/doctor/admin role-denial tests pass hon; no uncaught browser errors
  ya horizontal overflow ho.

**Verification**
- Synthetic browser flow verified assigned patient history, empty report/vitals
  states, composing/issuing and reviewing a doctor-issued prescription, and
  admin verification confirmation, cancellation, revocation, and server refresh.
- An intercepted history API failure appeared as an accessible error and the
  retry recovered. Unverified doctors saw the pending state; the patient-only
  informational risk-score presentation remains unchanged.
- Browser had no uncaught JavaScript errors or horizontal overflow at 320px,
  390px, 768px, and 1440px. `pytest -q`: 54 passed; JavaScript syntax,
  Python compilation, and `git diff --check` pass. All browser records were
  synthetic and removed after verification.

**Status:** Complete

## Improvement Phase 5 — Quality gates and safe demo release

**Goal:** Portfolio demo ko repeatably test aur safely deploy karne layak
banana, bina ise production medical service claim kiye.

**Work**
- [ ] Patient → appointment → doctor → prescription ke critical happy paths
  ke end-to-end tests add karo; error/authorization cases bhi cover hon.
- [ ] GitHub Actions me pytest, Python/JavaScript syntax checks aur dependency
  consistency checks run karao.
- [ ] Fresh database setup aur migration upgrade ko documented commands se
  verify karo.
- [ ] Demo ke liye synthetic seed data aur reset instructions do; production
  secrets ko source control se bahar rakho.
- [ ] HTTPS, production WSGI server, environment configuration, backup/logging
  basics aur known limitations document karo.
- [ ] README me screenshots/demo walkthrough, local setup, tests aur demo
  credentials ke safe handling instructions add karo. Public demo me default
  ya shared passwords mat rakho.

**Done when**
- [ ] CI fresh checkout par pass ho.
- [ ] Demo me sirf synthetic data ho aur user real patient records upload na
  kare.
- [ ] Secret scan me real credentials na hon; `.env` ignored/untracked rahe.
- [ ] Deployment clearly demo/non-medical status aur AI limitations bataye.
- [ ] Qualified privacy, security aur regulatory review ke bina real patient
  use ka koi claim na ho.

**Status:** Not started

## Recommended next step

Improvement Phase 4 complete hai. Agla recommended step Improvement Phase 5
(quality gates and safe demo release) hai. Har phase shuru karte waqt uske
checklist items ko exact scope ke hisaab se confirm karo; phase complete tabhi
mark karo jab uske tests aur manual checks pass hon.
