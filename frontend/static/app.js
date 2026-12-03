const apiStatus = document.querySelector("#api-status");
const dialog = document.querySelector("#auth-dialog");
const form = document.querySelector("#auth-form");
const authTitle = document.querySelector("#auth-title");
const authSubmit = document.querySelector("#auth-submit");
const formMessage = document.querySelector("#form-message");
const dashboard = document.querySelector("#dashboard");
const dashboardRole = document.querySelector("#dashboard-role");
const dashboardTitle = document.querySelector("#dashboard-title");
const dashboardSubtitle = document.querySelector("#dashboard-subtitle");
const dashboardStatus = document.querySelector("#dashboard-status");
const dashboardMetrics = document.querySelector("#dashboard-metrics");
const dashboardContent = document.querySelector("#dashboard-content");
const navActions = document.querySelector("#nav-actions");
const workspaceActions = document.querySelector("#workspace-actions");
const workspaceIdentity = document.querySelector("#workspace-identity");
const authDescription = document.querySelector("#auth-description");
const emailInput = document.querySelector("#email");
const passwordInput = document.querySelector("#password");
const publicSections = document.querySelectorAll(".public-section");
let authMode = "login";

const riskFields = [
    ["polyuria", "Frequent urination"],
    ["polydipsia", "Excessive thirst"],
    ["sudden_weight_loss", "Sudden weight loss"],
    ["weakness", "Weakness"],
    ["polyphagia", "Increased hunger"],
    ["genital_thrush", "Genital thrush"],
    ["visual_blurring", "Blurred vision"],
    ["itching", "Itching"],
    ["irritability", "Irritability"],
    ["delayed_healing", "Delayed healing"],
    ["partial_paresis", "Partial weakness or reduced movement"],
    ["muscle_stiffness", "Muscle stiffness"],
    ["alopecia", "Hair loss"],
    ["obesity", "Obesity"],
];

const maxReportFileSize = 10 * 1024 * 1024;
const allowedReportMimeTypes = new Set([
    "application/pdf",
    "image/jpeg",
    "image/png",
]);
const vitalTypeOptions = [
    {value: "blood_pressure_systolic", label: "Systolic blood pressure", unit: "mmHg", min: 50, max: 300, step: 1},
    {value: "blood_pressure_diastolic", label: "Diastolic blood pressure", unit: "mmHg", min: 30, max: 200, step: 1},
    {value: "heart_rate", label: "Heart rate", unit: "bpm", min: 30, max: 250, step: 1},
    {value: "glucose", label: "Blood glucose", unit: "mg/dL", min: 20, max: 600, step: 1},
    {value: "temperature", label: "Temperature", unit: "°C", min: 30, max: 45, step: 0.1},
    {value: "weight", label: "Weight", unit: "kg", min: 1, max: 500, step: 0.1},
    {value: "oxygen_saturation", label: "Oxygen saturation", unit: "%", min: 50, max: 100, step: 0.1},
];

function accessToken() {
    return localStorage.getItem("swasthsetu_access_token");
}

async function apiRequest(path, options = {}) {
    const headers = {...options.headers};
    if (accessToken()) {
        headers.Authorization = `Bearer ${accessToken()}`;
    }
    if (options.body && !(options.body instanceof FormData)) {
        headers["Content-Type"] = "application/json";
    }

    const response = await fetch(path, {...options, headers});
    let body;
    try {
        body = await response.json();
    } catch (_error) {
        throw new Error("The server returned an unreadable response.");
    }
    if (!response.ok) {
        throw new Error(body.error?.message || "The request failed.");
    }
    return body.data;
}

function addText(parent, tagName, text, className = "") {
    const element = document.createElement(tagName);
    element.textContent = text;
    if (className) {
        element.className = className;
    }
    parent.append(element);
    return element;
}

function setDashboardStatus(message, state = "info", busy = false) {
    dashboardStatus.textContent = message;
    dashboardStatus.className = `dashboard-status dashboard-status-${state}`;
    dashboardStatus.setAttribute("aria-busy", String(busy));
}

function openAuth(mode) {
    authMode = mode;
    const registering = mode === "register";
    authTitle.textContent = registering ? "Create patient account" : "Sign in";
    authSubmit.textContent = mode === "register" ? "Create account" : "Login";
    authDescription.textContent = registering
        ? "Patient accounts can be created here. Doctor and admin accounts are provisioned by an administrator."
        : "Sign in with your patient, doctor, or administrator account.";
    passwordInput.autocomplete = registering ? "new-password" : "current-password";
    setAuthMessage("");
    dialog.showModal();
    emailInput.focus();
}

function setAuthMessage(message, state = "info") {
    formMessage.textContent = message;
    formMessage.className = `form-message form-message-${state}`;
    formMessage.setAttribute("role", state === "error" ? "alert" : "status");
}

function appendEmptyState(parent, message) {
    addText(parent, "p", message, "empty-state");
}

function renderMetrics(metrics) {
    dashboardMetrics.replaceChildren();
    for (const [label, value] of metrics) {
        const card = document.createElement("article");
        card.className = "metric-card";
        addText(card, "span", label, "metric-label");
        addText(card, "strong", String(value), "metric-value");
        dashboardMetrics.append(card);
    }
}

function renderPatientRiskAssessment() {
    const section = document.createElement("section");
    section.className = "dashboard-section";
    addText(section, "h2", "Diabetes screening-pattern score");
    addText(
        section,
        "p",
        "Answer for yourself. This informational assessment is not saved.",
        "muted-text",
    );
    addText(
        section,
        "p",
        "The model was trained on a small survey dataset and does not diagnose diabetes or estimate a calibrated probability. Do not use the score to make treatment decisions.",
        "risk-disclaimer",
    );

    const form = document.createElement("form");
    form.className = "risk-form";
    const ageLabel = document.createElement("label");
    ageLabel.append(document.createTextNode("Age"));
    const ageInput = document.createElement("input");
    ageInput.name = "age";
    ageInput.type = "number";
    ageInput.min = "16";
    ageInput.max = "90";
    ageInput.required = true;
    ageInput.inputMode = "numeric";
    ageLabel.append(ageInput);
    form.append(ageLabel);

    const fields = document.createElement("div");
    fields.className = "risk-fields";
    const inputs = new Map();
    for (const [name, labelText] of riskFields) {
        const label = document.createElement("label");
        label.append(document.createTextNode(labelText));
        const select = document.createElement("select");
        select.name = name;
        select.required = true;
        const prompt = document.createElement("option");
        prompt.value = "";
        prompt.textContent = "Choose an answer";
        const yes = document.createElement("option");
        yes.value = "yes";
        yes.textContent = "Yes";
        const no = document.createElement("option");
        no.value = "no";
        no.textContent = "No";
        select.append(prompt, yes, no);
        label.append(select);
        fields.append(label);
        inputs.set(name, select);
    }
    form.append(fields);

    const submit = document.createElement("button");
    submit.className = "button button-primary";
    submit.type = "submit";
    submit.textContent = "Calculate informational score";
    form.append(submit);

    const result = document.createElement("div");
    result.className = "risk-result";
    result.setAttribute("aria-live", "polite");
    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        const payload = {age: Number(ageInput.value)};
        for (const [name, select] of inputs) {
            payload[name] = select.value === "yes";
        }
        submit.disabled = true;
        result.replaceChildren();
        addText(result, "p", "Calculating the informational score...", "muted-text");
        try {
            const response = await apiRequest(
                "/api/v1/patients/me/diabetes-risk",
                {method: "POST", body: JSON.stringify(payload)},
            );
            const assessment = response.assessment;
            result.replaceChildren();
            addText(
                result,
                "h3",
                `Model score (not a probability): ${assessment.model_score_percent}%`,
            );
            addText(result, "p", assessment.disclaimer);
            addText(result, "p", assessment.guidance);
            addText(
                result,
                "p",
                "This assessment was not saved to your account.",
                "muted-text",
            );
        } catch (error) {
            result.replaceChildren();
            const message = addText(result, "p", error.message, "dashboard-error");
            message.setAttribute("role", "alert");
        } finally {
            submit.disabled = false;
        }
    });
    section.append(form, result);
    dashboardContent.append(section);
}

function createPortalSection(title, description) {
    const section = document.createElement("section");
    section.className = "dashboard-section";
    addText(section, "h2", title);
    if (description) {
        addText(section, "p", description, "muted-text");
    }
    return section;
}

function appendPortalField(parent, labelText, name, options = {}) {
    const control = document.createElement(options.multiline ? "textarea" : "input");
    if (!options.multiline) {
        control.type = options.type || "text";
    }
    control.name = name;
    control.required = Boolean(options.required);
    if (options.maxLength) {
        control.maxLength = options.maxLength;
    }
    if (options.min !== undefined) {
        control.min = String(options.min);
    }
    if (options.max !== undefined) {
        control.max = String(options.max);
    }
    if (options.step !== undefined) {
        control.step = String(options.step);
    }
    if (options.placeholder) {
        control.placeholder = options.placeholder;
    }
    if (options.readOnly) {
        control.readOnly = true;
    }
    const label = document.createElement("label");
    label.append(document.createTextNode(labelText), control);
    parent.append(label);
    return control;
}

function appendPortalSelect(parent, labelText, name, options) {
    const select = document.createElement("select");
    select.name = name;
    select.required = true;
    for (const option of options) {
        const element = document.createElement("option");
        element.value = option.value;
        element.textContent = option.label;
        select.append(element);
    }
    const label = document.createElement("label");
    label.append(document.createTextNode(labelText), select);
    parent.append(label);
    return select;
}

function createPortalMessage(parent) {
    const message = document.createElement("p");
    message.className = "portal-message";
    message.setAttribute("role", "status");
    message.setAttribute("aria-live", "polite");
    parent.append(message);
    return message;
}

function setPortalMessage(message, text, isError = false) {
    message.textContent = text;
    message.className = isError
        ? "portal-message portal-message-error"
        : "portal-message";
    message.setAttribute("role", isError ? "alert" : "status");
}

function localDateString() {
    const now = new Date();
    return new Date(now.getTime() - now.getTimezoneOffset() * 60000)
        .toISOString()
        .slice(0, 10);
}

function localDateTimeString() {
    const now = new Date();
    return new Date(now.getTime() - now.getTimezoneOffset() * 60000)
        .toISOString()
        .slice(0, 16);
}

function formatRecordDate(value) {
    const parsed = new Date(value.length === 10 ? `${value}T00:00:00` : value);
    return Number.isNaN(parsed.getTime()) ? value : parsed.toLocaleString();
}

function formatFileSize(bytes) {
    if (bytes < 1024 * 1024) {
        return `${Math.max(1, Math.round(bytes / 1024))} KB`;
    }
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

async function downloadReportFile(reportId, filename) {
    const response = await fetch(
        `/api/v1/patients/me/reports/${reportId}/download`,
        {headers: {Authorization: `Bearer ${accessToken()}`}},
    );
    if (!response.ok) {
        let message = "The report could not be downloaded.";
        try {
            const body = await response.json();
            message = body.error?.message || message;
        } catch (error) {
            if (!(error instanceof SyntaxError)) {
                throw error;
            }
        }
        throw new Error(message);
    }
    const objectUrl = URL.createObjectURL(await response.blob());
    const link = document.createElement("a");
    link.href = objectUrl;
    link.download = filename;
    document.body.append(link);
    link.click();
    link.remove();
    window.setTimeout(() => URL.revokeObjectURL(objectUrl), 1000);
}

function formatAppointmentDateTime(value) {
    const date = new Date(value);
    return Number.isNaN(date.getTime())
        ? value
        : date.toLocaleString([], {dateStyle: "medium", timeStyle: "short"});
}

function createAppointmentSlotSearch(doctors, actionLabel, onChooseSlot) {
    const element = document.createElement("div");
    element.className = "appointment-slot-search";
    const form = document.createElement("form");
    form.className = "portal-form portal-grid";
    const doctorSelect = appendPortalSelect(
        form,
        "Verified doctor",
        "doctor_id",
        [
            {value: "", label: "Choose a verified doctor"},
            ...doctors.map((doctor) => ({
                value: String(doctor.id),
                label: doctor.email,
            })),
        ],
    );
    const dateInput = appendPortalField(
        form,
        "Appointment date",
        "date",
        {type: "date", required: true},
    );
    dateInput.min = localDateString();
    dateInput.value = localDateString();
    dateInput.addEventListener("focus", () => {
        dateInput.min = localDateString();
    });
    const searchButton = document.createElement("button");
    searchButton.className = "button button-secondary";
    searchButton.type = "submit";
    searchButton.textContent = "Find available times";
    searchButton.disabled = doctors.length === 0;
    form.append(searchButton);
    const message = createPortalMessage(element);
    const results = document.createElement("div");
    results.className = "record-list";
    appendEmptyState(
        results,
        doctors.length
            ? "Choose a doctor and date to see available times."
            : "No verified doctors are available right now.",
    );
    element.append(form, message, results);

    async function search(showValidation = false) {
        if (!doctorSelect.value || !dateInput.value) {
            if (showValidation) {
                form.reportValidity();
            }
            return;
        }
        searchButton.disabled = true;
        results.replaceChildren();
        appendEmptyState(results, "Loading available times...");
        setPortalMessage(message, "Checking the selected doctor's schedule...");
        const query = new URLSearchParams({
            doctor_id: doctorSelect.value,
            date: dateInput.value,
        });
        try {
            const result = await apiRequest(
                `/api/v1/appointments/slots?${query}`,
            );
            results.replaceChildren();
            if (!result.slots.length) {
                appendEmptyState(results, "No available times for this date.");
                setPortalMessage(message, "Schedule search complete.");
                return;
            }
            for (const slot of result.slots) {
                const card = document.createElement("article");
                card.className = "record-card appointment-slot-card";
                addText(
                    card,
                    "p",
                    `${formatAppointmentDateTime(slot.slot_start)} – ${new Date(slot.slot_end).toLocaleTimeString([], {hour: "2-digit", minute: "2-digit"})}`,
                    "appointment-time",
                );
                const choose = document.createElement("button");
                choose.className = "button button-primary";
                choose.type = "button";
                choose.textContent = actionLabel;
                choose.addEventListener("click", async () => {
                    choose.disabled = true;
                    try {
                        await onChooseSlot(slot);
                    } catch (error) {
                        await search();
                        setPortalMessage(message, error.message, true);
                        choose.disabled = false;
                    }
                });
                card.append(choose);
                results.append(card);
            }
            setPortalMessage(message, "Available times loaded.");
        } catch (error) {
            results.replaceChildren();
            const errorMessage = addText(
                results,
                "p",
                error.message,
                "dashboard-error",
            );
            errorMessage.setAttribute("role", "alert");
            setPortalMessage(message, error.message, true);
        } finally {
            searchButton.disabled = doctors.length === 0;
        }
    }

    form.addEventListener("submit", (event) => {
        event.preventDefault();
        void search(true);
    });

    function setDoctors(availableDoctors) {
        doctors = availableDoctors;
        doctorSelect.replaceChildren();
        const prompt = document.createElement("option");
        prompt.value = "";
        prompt.textContent = "Choose a verified doctor";
        doctorSelect.append(prompt);
        for (const doctor of doctors) {
            const option = document.createElement("option");
            option.value = String(doctor.id);
            option.textContent = doctor.email;
            doctorSelect.append(option);
        }
        searchButton.disabled = doctors.length === 0;
        results.replaceChildren();
        appendEmptyState(
            results,
            doctors.length
                ? "Choose a doctor and date to see available times."
                : "No verified doctors are available right now.",
        );
    }

    return {
        element,
        search,
        setDoctors,
        setMessage: (text, isError = false) =>
            setPortalMessage(message, text, isError),
    };
}

function createPatientAppointmentsSection() {
    let doctors = [];
    const section = createPortalSection(
        "Appointments",
        "Choose a verified doctor to view real available times, then manage your booked visits.",
    );
    const appointmentMessage = createPortalMessage(section);
    const search = createAppointmentSlotSearch(
        [],
        "Book this time",
        async (slot) => {
            setPortalMessage(appointmentMessage, "Booking appointment...");
            try {
                await apiRequest("/api/v1/appointments", {
                    method: "POST",
                    body: JSON.stringify({slot_id: slot.id}),
                });
                await refreshAppointments();
                await search.search();
                setPortalMessage(appointmentMessage, "Appointment booked.");
                search.setMessage("Appointment booked.");
            } catch (error) {
                setPortalMessage(appointmentMessage, error.message, true);
                throw error;
            }
        },
    );
    section.append(search.element);
    const listSection = document.createElement("div");
    listSection.className = "record-list";
    const listHeading = document.createElement("h3");
    listHeading.textContent = "Your appointments";
    section.append(listHeading, listSection);

    async function refreshAppointments() {
        listSection.replaceChildren();
        appendEmptyState(listSection, "Loading your appointments...");
        try {
            const result = await apiRequest("/api/v1/appointments/me");
            listSection.replaceChildren();
            if (!result.appointments.length) {
                appendEmptyState(listSection, "You have no appointments yet.");
                return;
            }
            const doctorById = new Map(
                doctors.map((doctor) => [doctor.id, doctor]),
            );
            for (const appointment of result.appointments) {
                const card = document.createElement("article");
                card.className = "record-card appointment-card";
                addText(
                    card,
                    "h3",
                    doctorById.get(appointment.doctor_id)?.email
                        || `Doctor account #${appointment.doctor_id}`,
                );
                const status = addText(
                    card,
                    "span",
                    appointment.status === "booked" ? "Booked" : "Cancelled",
                    `appointment-status appointment-status-${appointment.status}`,
                );
                status.setAttribute("aria-label", `Appointment ${appointment.status}`);
                if (appointment.slot) {
                    addText(
                        card,
                        "p",
                        formatAppointmentDateTime(appointment.slot.slot_start),
                        "appointment-time",
                    );
                } else {
                    addText(card, "p", "This appointment has been cancelled.", "muted-text");
                }

                if (appointment.status === "booked") {
                    const actions = document.createElement("div");
                    actions.className = "record-actions";
                    const cancel = document.createElement("button");
                    cancel.className = "button button-danger";
                    cancel.type = "button";
                    cancel.textContent = "Cancel appointment";
                    cancel.addEventListener("click", async () => {
                        if (!window.confirm("Cancel this appointment?")) {
                            return;
                        }
                        cancel.disabled = true;
                        try {
                            await apiRequest(
                                `/api/v1/appointments/${appointment.id}/cancel`,
                                {method: "POST"},
                            );
                            await refreshAppointments();
                            await search.search();
                            setPortalMessage(appointmentMessage, "Appointment cancelled.");
                            search.setMessage("Appointment cancelled.");
                        } catch (error) {
                            await refreshAppointments();
                            setPortalMessage(appointmentMessage, error.message, true);
                            search.setMessage(error.message, true);
                            cancel.disabled = false;
                        }
                    });
                    const reschedule = document.createElement("button");
                    reschedule.className = "button button-secondary";
                    reschedule.type = "button";
                    reschedule.textContent = "Reschedule";
                    let reschedulePanel = null;
                    reschedule.addEventListener("click", () => {
                        if (reschedulePanel) {
                            reschedulePanel.remove();
                            reschedulePanel = null;
                            reschedule.textContent = "Reschedule";
                            return;
                        }
                        reschedulePanel = document.createElement("div");
                        reschedulePanel.className = "appointment-reschedule";
                        const slotSearch = createAppointmentSlotSearch(
                            doctors,
                            "Move appointment here",
                            async (slot) => {
                                setPortalMessage(appointmentMessage, "Rescheduling appointment...");
                                try {
                                    await apiRequest(
                                        `/api/v1/appointments/${appointment.id}/reschedule`,
                                        {
                                            method: "POST",
                                            body: JSON.stringify({slot_id: slot.id}),
                                        },
                                    );
                                    await refreshAppointments();
                                    await slotSearch.search();
                                    setPortalMessage(
                                        appointmentMessage,
                                        "Appointment rescheduled.",
                                    );
                                    slotSearch.setMessage("Appointment rescheduled.");
                                } catch (error) {
                                    await refreshAppointments();
                                    setPortalMessage(appointmentMessage, error.message, true);
                                    throw error;
                                }
                            },
                        );
                        reschedulePanel.append(slotSearch.element);
                        card.append(reschedulePanel);
                        reschedule.textContent = "Close rescheduling";
                    });
                    actions.append(cancel, reschedule);
                    card.append(actions);
                }
                listSection.append(card);
            }
        } catch (error) {
            listSection.replaceChildren();
            const message = addText(
                listSection,
                "p",
                error.message,
                "dashboard-error",
            );
            message.setAttribute("role", "alert");
        }
    }

    return {
        section,
        refresh: refreshAppointments,
        setDoctors: (availableDoctors) => {
            doctors = availableDoctors;
            search.setDoctors(availableDoctors);
            setPortalMessage(
                appointmentMessage,
                availableDoctors.length
                    ? "Verified doctor directory loaded."
                    : "No verified doctors are available right now.",
            );
            return refreshAppointments();
        },
        setDirectoryError: (error) => {
            search.setMessage(error.message, true);
            setPortalMessage(appointmentMessage, error.message, true);
        },
    };
}

function createPatientPrescriptionsSection() {
    const section = createPortalSection(
        "Prescriptions",
        "Doctor-issued prescriptions and extracted drafts are shown in separate sections.",
    );
    const message = createPortalMessage(section);
    const issuedSection = document.createElement("section");
    issuedSection.className = "prescription-list-section";
    addText(issuedSection, "h3", "Doctor-issued prescriptions");
    const issuedList = document.createElement("div");
    issuedList.className = "record-list";
    issuedSection.append(issuedList);
    const draftsSection = document.createElement("section");
    draftsSection.className = "prescription-list-section";
    addText(draftsSection, "h3", "Extracted drafts to review");
    addText(
        draftsSection,
        "p",
        "Extracted text may be incomplete or incorrect. Drafts are not prescriptions or treatment instructions; confirm them with a clinician.",
        "prescription-warning",
    );
    const draftList = document.createElement("div");
    draftList.className = "record-list";
    draftsSection.append(draftList);
    section.append(issuedSection, draftsSection);

    function renderIssuedPrescriptions(prescriptions) {
        issuedList.replaceChildren();
        if (!prescriptions.length) {
            appendEmptyState(issuedList, "No doctor-issued prescriptions yet.");
            return;
        }
        for (const prescription of prescriptions) {
            const card = document.createElement("article");
            card.className = "record-card";
            addText(card, "span", "Doctor-issued", "prescription-status prescription-status-issued");
            addText(card, "h4", `Prescription #${prescription.id}`);
            addText(
                card,
                "p",
                `Doctor account #${prescription.doctor_id} · Appointment #${prescription.appointment_id} · ${formatRecordDate(prescription.issued_at)}`,
                "muted-text",
            );
            const detailButton = document.createElement("button");
            detailButton.className = "button button-secondary";
            detailButton.type = "button";
            detailButton.textContent = "View prescription details";
            const details = document.createElement("div");
            details.className = "record-detail";
            details.hidden = true;
            detailButton.addEventListener("click", async () => {
                if (!details.hidden) {
                    details.hidden = true;
                    detailButton.textContent = "View prescription details";
                    return;
                }
                detailButton.disabled = true;
                detailButton.textContent = "Loading details...";
                details.replaceChildren();
                addText(details, "p", "Loading prescription...", "muted-text");
                try {
                    const result = await apiRequest(
                        `/api/v1/patients/me/prescriptions/${prescription.id}`,
                    );
                    details.replaceChildren();
                    addText(details, "h5", "Issued medication");
                    for (const medicine of result.prescription.medicines) {
                        addText(
                            details,
                            "p",
                            `${medicine.medicine} · ${medicine.dose} · ${medicine.frequency}`,
                        );
                    }
                    details.hidden = false;
                    detailButton.textContent = "Hide prescription details";
                } catch (error) {
                    details.replaceChildren();
                    const errorMessage = addText(
                        details,
                        "p",
                        error.message,
                        "dashboard-error",
                    );
                    errorMessage.setAttribute("role", "alert");
                    details.hidden = false;
                    detailButton.textContent = "Retry prescription details";
                } finally {
                    detailButton.disabled = false;
                }
            });
            card.append(detailButton, details);
            issuedList.append(card);
        }
    }

    function renderPrescriptionDrafts(drafts) {
        draftList.replaceChildren();
        if (!drafts.length) {
            appendEmptyState(draftList, "No extracted drafts to review.");
            return;
        }
        for (const draft of drafts) {
            const card = document.createElement("article");
            card.className = "record-card prescription-draft";
            addText(
                card,
                "span",
                "Extracted draft · not doctor-issued",
                "prescription-status prescription-status-draft",
            );
            addText(card, "h4", draft.title);
            const draftSource = draft.source_report_id
                ? `Source report #${draft.source_report_id}`
                : "No source report attached";
            addText(
                card,
                "p",
                `${draftSource} · ${draft.prescription_date}`,
                "muted-text",
            );
            const form = document.createElement("form");
            form.className = "portal-form draft-medicine-form";
            const medicineRows = [];
            for (const medicine of draft.medicines) {
                const row = document.createElement("div");
                row.className = "medicine-editor-row";
                const medicineInput = appendPortalField(
                    row,
                    "Medicine",
                    "medicine",
                    {maxLength: 150, required: true},
                );
                medicineInput.value = medicine.medicine;
                const doseInput = appendPortalField(
                    row,
                    "Dose",
                    "dose",
                    {maxLength: 100, required: true},
                );
                doseInput.value = medicine.dose;
                const frequencyInput = appendPortalField(
                    row,
                    "Frequency",
                    "frequency",
                    {maxLength: 100, required: true},
                );
                frequencyInput.value = medicine.frequency;
                form.append(row);
                medicineRows.push({medicineInput, doseInput, frequencyInput});
            }
            const save = document.createElement("button");
            save.className = "button button-secondary";
            save.type = "submit";
            save.textContent = "Save draft review";
            form.append(save);
            const draftMessage = createPortalMessage(card);
            form.addEventListener("submit", async (event) => {
                event.preventDefault();
                save.disabled = true;
                setPortalMessage(draftMessage, "Saving draft changes...");
                const medicines = medicineRows.map((row) => ({
                    medicine: row.medicineInput.value.trim(),
                    dose: row.doseInput.value.trim(),
                    frequency: row.frequencyInput.value.trim(),
                }));
                try {
                    const result = await apiRequest(
                        `/api/v1/patients/me/prescription-drafts/${draft.id}`,
                        {
                            method: "PATCH",
                            body: JSON.stringify({medicines}),
                        },
                    );
                    result.prescription.medicines.forEach((medicine, index) => {
                        medicineRows[index].medicineInput.value = medicine.medicine;
                        medicineRows[index].doseInput.value = medicine.dose;
                        medicineRows[index].frequencyInput.value = medicine.frequency;
                    });
                    setPortalMessage(
                        draftMessage,
                        "Draft saved. It is still not a doctor-issued prescription.",
                    );
                } catch (error) {
                    setPortalMessage(draftMessage, error.message, true);
                } finally {
                    save.disabled = false;
                }
            });
            card.append(form);
            draftList.append(card);
        }
    }

    async function refresh() {
        setPortalMessage(message, "Loading prescriptions...");
        try {
            const [issued, drafts] = await Promise.all([
                apiRequest("/api/v1/patients/me/prescriptions"),
                apiRequest("/api/v1/patients/me/prescription-drafts"),
            ]);
            renderIssuedPrescriptions(issued.prescriptions);
            renderPrescriptionDrafts(drafts.prescription_drafts);
            setPortalMessage(message, "Prescription information loaded.");
        } catch (error) {
            issuedList.replaceChildren();
            draftList.replaceChildren();
            const errorMessage = addText(
                issuedList,
                "p",
                error.message,
                "dashboard-error",
            );
            errorMessage.setAttribute("role", "alert");
            setPortalMessage(message, error.message, true);
        }
    }

    return {section, refresh};
}

async function loadPatientPortal() {
    dashboardContent.replaceChildren();
    setDashboardStatus("Loading your profile and health records...", "info", true);

    const profileSection = createPortalSection(
        "Your profile",
        "Keep your personal details up to date. These details belong to your account.",
    );
    const profileForm = document.createElement("form");
    profileForm.className = "portal-form portal-grid";
    const profileFields = new Map();
    for (const [field, label, type, maxLength] of [
        ["full_name", "Full name", "text", 120],
        ["phone", "Phone", "tel", 20],
        ["date_of_birth", "Date of birth", "date", undefined],
        ["gender", "Gender", "text", 30],
        ["blood_group", "Blood group", "text", 10],
        ["address", "Address", "textarea", 500],
    ]) {
        const control = appendPortalField(
            profileForm,
            label,
            field,
            {
                type,
                multiline: type === "textarea",
                maxLength,
            },
        );
        if (field === "date_of_birth") {
            control.max = localDateString();
        }
        profileFields.set(field, control);
    }
    const profileSave = document.createElement("button");
    profileSave.className = "button button-primary";
    profileSave.type = "submit";
    profileSave.textContent = "Save profile";
    profileForm.append(profileSave);
    const profileMessage = createPortalMessage(profileSection);
    profileForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        profileSave.disabled = true;
        setPortalMessage(profileMessage, "Saving your profile...");
        const payload = Object.fromEntries(
            [...profileFields].map(([field, control]) => [
                field,
                control.value || null,
            ]),
        );
        try {
            const result = await apiRequest("/api/v1/patients/me/profile", {
                method: "PATCH",
                body: JSON.stringify(payload),
            });
            for (const [field, control] of profileFields) {
                control.value = result.profile[field] || "";
            }
            setPortalMessage(profileMessage, "Profile saved.");
        } catch (error) {
            setPortalMessage(profileMessage, error.message, true);
        } finally {
            profileSave.disabled = false;
        }
    });
    profileSection.append(profileForm);

    const familySection = createPortalSection(
        "Family members",
        "Manage family profiles separately from your own health records.",
    );
    const familyMessage = createPortalMessage(familySection);
    const familyList = document.createElement("div");
    familyList.className = "record-list";
    familySection.append(familyList);
    let familyMembers = [];
    let editingMemberId = null;
    let confirmingDeleteId = null;
    let subjectSelect;
    let refreshRecordData;

    function createFamilyForm(member, submitLabel, onSubmit) {
        const form = document.createElement("form");
        form.className = "portal-form portal-grid family-member-form";
        const fields = new Map();
        for (const [field, label, type, maxLength, required] of [
            ["name", "Name", "text", 120, true],
            ["relationship", "Relationship", "text", 50, true],
            ["date_of_birth", "Date of birth", "date", undefined, false],
            ["gender", "Gender", "text", 30, false],
            ["blood_group", "Blood group", "text", 10, false],
        ]) {
            const control = appendPortalField(
                form,
                label,
                field,
                {type, maxLength, required},
            );
            if (field === "date_of_birth") {
                control.max = localDateString();
            }
            control.value = member?.[field] || "";
            fields.set(field, control);
        }
        const actions = document.createElement("div");
        actions.className = "record-actions";
        const submit = document.createElement("button");
        submit.className = "button button-primary";
        submit.type = "submit";
        submit.textContent = submitLabel;
        actions.append(submit);
        if (member) {
            const cancel = document.createElement("button");
            cancel.className = "button button-secondary";
            cancel.type = "button";
            cancel.textContent = "Cancel";
            cancel.addEventListener("click", () => {
                editingMemberId = null;
                confirmingDeleteId = null;
                renderFamilyMembers();
            });
            actions.append(cancel);
        }
        form.append(actions);
        form.addEventListener("submit", async (event) => {
            event.preventDefault();
            submit.disabled = true;
            const payload = Object.fromEntries(
                [...fields].map(([field, control]) => [
                    field,
                    control.value || null,
                ]),
            );
            try {
                await onSubmit(payload);
            } finally {
                submit.disabled = false;
            }
        });
        return form;
    }

    function updateSubjectOptions(previousValue = subjectSelect.value) {
        subjectSelect.replaceChildren();
        const selfOption = document.createElement("option");
        selfOption.value = "";
        selfOption.textContent = "My records";
        subjectSelect.append(selfOption);
        for (const member of familyMembers) {
            const option = document.createElement("option");
            option.value = String(member.id);
            option.textContent = `${member.name} (${member.relationship})`;
            subjectSelect.append(option);
        }
        subjectSelect.value = familyMembers.some(
            (member) => String(member.id) === previousValue,
        )
            ? previousValue
            : "";
    }

    function renderFamilyMembers() {
        familyList.replaceChildren();
        if (!familyMembers.length) {
            appendEmptyState(familyList, "No family members added yet.");
            return;
        }
        for (const member of familyMembers) {
            const card = document.createElement("article");
            card.className = "record-card";
            addText(card, "h3", member.name);
            const details = [member.relationship];
            if (member.date_of_birth) {
                details.push(`Date of birth: ${member.date_of_birth}`);
            }
            if (member.gender) {
                details.push(`Gender: ${member.gender}`);
            }
            if (member.blood_group) {
                details.push(`Blood group: ${member.blood_group}`);
            }
            addText(card, "p", details.join(" · "), "muted-text");

            if (confirmingDeleteId === member.id) {
                addText(
                    card,
                    "p",
                    "Remove this family member? Linked reports, vitals, or prescription records prevent deletion.",
                    "muted-text",
                );
                const confirmActions = document.createElement("div");
                confirmActions.className = "record-actions";
                const confirmButton = document.createElement("button");
                confirmButton.className = "button button-danger";
                confirmButton.type = "button";
                confirmButton.textContent = "Confirm delete";
                confirmButton.addEventListener("click", async () => {
                    confirmButton.disabled = true;
                    setPortalMessage(familyMessage, "Removing family member...");
                    try {
                        await apiRequest(
                            `/api/v1/patients/me/family-members/${member.id}`,
                            {method: "DELETE"},
                        );
                        const selected = subjectSelect.value;
                        if (selected === String(member.id)) {
                            subjectSelect.value = "";
                        }
                        confirmingDeleteId = null;
                        await loadFamilyMembers();
                        await refreshRecordData();
                        setPortalMessage(familyMessage, "Family member removed.");
                    } catch (error) {
                        setPortalMessage(familyMessage, error.message, true);
                        confirmButton.disabled = false;
                    }
                });
                const cancelButton = document.createElement("button");
                cancelButton.className = "button button-secondary";
                cancelButton.type = "button";
                cancelButton.textContent = "Keep member";
                cancelButton.addEventListener("click", () => {
                    confirmingDeleteId = null;
                    renderFamilyMembers();
                });
                confirmActions.append(confirmButton, cancelButton);
                card.append(confirmActions);
            } else if (editingMemberId === member.id) {
                card.append(
                    createFamilyForm(member, "Save changes", async (payload) => {
                        setPortalMessage(familyMessage, "Saving family member...");
                        try {
                            await apiRequest(
                                `/api/v1/patients/me/family-members/${member.id}`,
                                {
                                    method: "PATCH",
                                    body: JSON.stringify(payload),
                                },
                            );
                            editingMemberId = null;
                            await loadFamilyMembers();
                            setPortalMessage(familyMessage, "Family member updated.");
                        } catch (error) {
                            setPortalMessage(familyMessage, error.message, true);
                        }
                    }),
                );
            } else {
                const actions = document.createElement("div");
                actions.className = "record-actions";
                const editButton = document.createElement("button");
                editButton.className = "button button-secondary";
                editButton.type = "button";
                editButton.textContent = "Edit";
                editButton.addEventListener("click", () => {
                    editingMemberId = member.id;
                    confirmingDeleteId = null;
                    renderFamilyMembers();
                });
                const deleteButton = document.createElement("button");
                deleteButton.className = "button button-danger";
                deleteButton.type = "button";
                deleteButton.textContent = "Delete";
                deleteButton.addEventListener("click", () => {
                    confirmingDeleteId = member.id;
                    editingMemberId = null;
                    renderFamilyMembers();
                });
                actions.append(editButton, deleteButton);
                card.append(actions);
            }
            familyList.append(card);
        }
    }

    async function loadFamilyMembers() {
        const previousValue = subjectSelect.value;
        const result = await apiRequest("/api/v1/patients/me/family-members");
        familyMembers = result.family_members;
        updateSubjectOptions(previousValue);
        renderFamilyMembers();
    }

    const familyCreateForm = createFamilyForm(null, "Add family member", async (payload) => {
        setPortalMessage(familyMessage, "Adding family member...");
        try {
            await apiRequest("/api/v1/patients/me/family-members", {
                method: "POST",
                body: JSON.stringify(payload),
            });
            familyCreateForm.reset();
            await loadFamilyMembers();
            setPortalMessage(familyMessage, "Family member added.");
        } catch (error) {
            setPortalMessage(familyMessage, error.message, true);
        }
    });
    familySection.append(familyCreateForm);

    const subjectSection = createPortalSection(
        "Health records for",
        "Choose one person at a time. Your records and family members' records stay separate.",
    );
    subjectSelect = document.createElement("select");
    const subjectLabel = document.createElement("label");
    subjectLabel.append(document.createTextNode("Person"), subjectSelect);
    const subjectMessage = document.createElement("p");
    subjectMessage.className = "field-hint";
    subjectMessage.textContent = "Changing this selection reloads all lists below.";
    subjectSection.append(subjectLabel, subjectMessage);
    subjectSelect.addEventListener("change", () => {
        void refreshRecordData();
    });

    const appointmentPortal = createPatientAppointmentsSection();
    const prescriptionPortal = createPatientPrescriptionsSection();
    const reportSection = createPortalSection(
        "Reports",
        "Upload PDF, JPEG, or PNG files up to 10 MB. Use synthetic demo documents only; do not upload real personal health records.",
    );
    const reportForm = document.createElement("form");
    reportForm.className = "portal-form portal-grid";
    const reportTitle = appendPortalField(
        reportForm,
        "Report title",
        "title",
        {maxLength: 150, required: true},
    );
    const reportType = appendPortalSelect(
        reportForm,
        "Report type",
        "report_type",
        [
            {value: "lab", label: "Lab"},
            {value: "imaging", label: "Imaging"},
            {value: "prescription", label: "Prescription"},
            {value: "other", label: "Other"},
        ],
    );
    const reportDate = appendPortalField(
        reportForm,
        "Report date",
        "report_date",
        {type: "date", required: true},
    );
    reportDate.max = localDateString();
    reportDate.value = localDateString();
    const reportFile = appendPortalField(
        reportForm,
        "Choose a report file",
        "file",
        {
            type: "file",
            required: true,
        },
    );
    reportFile.accept = ".pdf,.jpg,.jpeg,.png,application/pdf,image/jpeg,image/png";
    const reportFileHelp = addText(
        reportForm,
        "p",
        "Maximum file size: 10 MB.",
        "field-hint",
    );
    reportFileHelp.id = "report-file-hint";
    reportFile.setAttribute("aria-describedby", reportFileHelp.id);
    const reportSubmit = document.createElement("button");
    reportSubmit.className = "button button-primary";
    reportSubmit.type = "submit";
    reportSubmit.textContent = "Upload report";
    reportForm.append(reportSubmit);
    const reportMessage = createPortalMessage(reportSection);
    const reportList = document.createElement("div");
    reportList.className = "record-list";
    reportSection.append(reportForm, reportList);

    async function renderReportDetails(parent, reportId) {
        parent.hidden = false;
        parent.replaceChildren();
        addText(parent, "p", "Loading report details...", "muted-text");
        try {
            const result = await apiRequest(
                `/api/v1/patients/me/reports/${reportId}`,
            );
            const report = result.report;
            parent.replaceChildren();
            addText(parent, "h4", report.title);
            const metadata = [
                `Type: ${report.report_type}`,
                `Date: ${report.report_date}`,
                `File: ${report.original_filename}`,
                `Size: ${formatFileSize(report.file_size)}`,
                `Person: ${report.subject_member_id ? familyMembers.find((member) => member.id === report.subject_member_id)?.name || "Family member" : "You"}`,
            ];
            for (const item of metadata) {
                addText(parent, "p", item);
            }
        } catch (error) {
            parent.replaceChildren();
            const message = addText(parent, "p", error.message, "dashboard-error");
            message.setAttribute("role", "alert");
        }
    }

    function renderReports(reports) {
        reportList.replaceChildren();
        if (!reports.length) {
            appendEmptyState(reportList, "No reports for this person yet.");
            return;
        }
        for (const report of reports) {
            const card = document.createElement("article");
            card.className = "record-card";
            addText(card, "h3", report.title);
            addText(
                card,
                "p",
                `${report.report_type} · ${report.report_date} · ${formatFileSize(report.file_size)}`,
                "muted-text",
            );
            const actions = document.createElement("div");
            actions.className = "record-actions";
            if (
                !report.subject_member_id
                && report.report_type === "prescription"
                && ["image/jpeg", "image/png"].includes(report.mime_type)
            ) {
                const extractButton = document.createElement("button");
                extractButton.className = "button button-secondary";
                extractButton.type = "button";
                extractButton.textContent = "Extract draft for review";
                extractButton.addEventListener("click", async () => {
                    extractButton.disabled = true;
                    setPortalMessage(
                        reportMessage,
                        "Reading the prescription image. The result will remain a draft.",
                    );
                    try {
                        await apiRequest(
                            `/api/v1/patients/me/reports/${report.id}/prescription-extraction`,
                            {method: "POST"},
                        );
                        await prescriptionPortal.refresh();
                        setPortalMessage(
                            reportMessage,
                            "Draft ready for review. It is not doctor-issued.",
                        );
                    } catch (error) {
                        setPortalMessage(reportMessage, error.message, true);
                    } finally {
                        extractButton.disabled = false;
                    }
                });
                actions.append(extractButton);
            }
            const detailButton = document.createElement("button");
            detailButton.className = "button button-secondary";
            detailButton.type = "button";
            detailButton.textContent = "View details";
            const detail = document.createElement("div");
            detail.className = "record-detail";
            detail.hidden = true;
            detailButton.addEventListener("click", async () => {
                if (!detail.hidden) {
                    detail.hidden = true;
                    detailButton.textContent = "View details";
                    return;
                }
                detailButton.disabled = true;
                detailButton.textContent = "Loading details...";
                await renderReportDetails(detail, report.id);
                detailButton.disabled = false;
                detailButton.textContent = "Hide details";
            });
            const downloadButton = document.createElement("button");
            downloadButton.className = "button button-secondary";
            downloadButton.type = "button";
            downloadButton.textContent = "Download";
            downloadButton.addEventListener("click", async () => {
                downloadButton.disabled = true;
                setPortalMessage(reportMessage, "Preparing report download...");
                try {
                    await downloadReportFile(report.id, report.original_filename);
                    setPortalMessage(reportMessage, "Download started.");
                } catch (error) {
                    setPortalMessage(reportMessage, error.message, true);
                } finally {
                    downloadButton.disabled = false;
                }
            });
            const deleteButton = document.createElement("button");
            deleteButton.className = "button button-danger";
            deleteButton.type = "button";
            deleteButton.textContent = "Delete";
            deleteButton.addEventListener("click", async () => {
                if (!window.confirm(`Permanently delete "${report.title}" and its uploaded file?`)) {
                    return;
                }
                deleteButton.disabled = true;
                setPortalMessage(reportMessage, "Deleting report...");
                try {
                    await apiRequest(
                        `/api/v1/patients/me/reports/${report.id}`,
                        {method: "DELETE"},
                    );
                    await refreshRecordData();
                    setPortalMessage(reportMessage, "Report deleted.");
                } catch (error) {
                    setPortalMessage(reportMessage, error.message, true);
                    deleteButton.disabled = false;
                }
            });
            actions.append(detailButton, downloadButton, deleteButton);
            card.append(actions, detail);
            reportList.append(card);
        }
    }

    reportForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        const file = reportFile.files[0];
        if (!file) {
            setPortalMessage(reportMessage, "Choose a report file first.", true);
            return;
        }
        if (!allowedReportMimeTypes.has(file.type)) {
            setPortalMessage(
                reportMessage,
                "Choose a PDF, JPEG, or PNG file.",
                true,
            );
            return;
        }
        if (file.size > maxReportFileSize) {
            setPortalMessage(
                reportMessage,
                "The selected file exceeds the 10 MB limit.",
                true,
            );
            return;
        }

        reportSubmit.disabled = true;
        setPortalMessage(reportMessage, "Uploading report...");
        const formData = new FormData();
        formData.append("title", reportTitle.value.trim());
        formData.append("report_type", reportType.value);
        formData.append("report_date", reportDate.value);
        formData.append("file", file);
        if (subjectSelect.value) {
            formData.append("subject_member_id", subjectSelect.value);
        }
        try {
            await apiRequest("/api/v1/patients/me/reports", {
                method: "POST",
                body: formData,
            });
            reportForm.reset();
            reportDate.value = localDateString();
            setPortalMessage(reportMessage, "Report uploaded.");
            await refreshRecordData();
        } catch (error) {
            setPortalMessage(reportMessage, error.message, true);
        } finally {
            reportSubmit.disabled = false;
        }
    });

    const vitalSection = createPortalSection(
        "Vitals",
        "Record a measurement with its value, unit, and time. Entries are stored for the selected person.",
    );
    const vitalForm = document.createElement("form");
    vitalForm.className = "portal-form portal-grid";
    const vitalType = appendPortalSelect(
        vitalForm,
        "Vital",
        "vital_type",
        vitalTypeOptions.map((option) => ({
            value: option.value,
            label: option.label,
        })),
    );
    const vitalValue = appendPortalField(
        vitalForm,
        "Value",
        "value",
        {type: "number", required: true},
    );
    const vitalUnit = appendPortalField(
        vitalForm,
        "Unit",
        "unit",
        {readOnly: true, required: true},
    );
    const measuredAt = appendPortalField(
        vitalForm,
        "Measured at",
        "measured_at",
        {type: "datetime-local", required: true},
    );
    function setCurrentMeasurementTime() {
        const currentTime = localDateTimeString();
        measuredAt.max = currentTime;
        measuredAt.value = currentTime;
    }
    setCurrentMeasurementTime();
    measuredAt.addEventListener("focus", () => {
        measuredAt.max = localDateTimeString();
    });
    const vitalNote = appendPortalField(
        vitalForm,
        "Note (optional)",
        "note",
        {multiline: true, maxLength: 500},
    );
    const vitalSubmit = document.createElement("button");
    vitalSubmit.className = "button button-primary";
    vitalSubmit.type = "submit";
    vitalSubmit.textContent = "Add vital";
    vitalForm.append(vitalSubmit);
    const vitalMessage = createPortalMessage(vitalSection);
    const vitalList = document.createElement("div");
    vitalList.className = "record-list";
    vitalSection.append(vitalForm, vitalList);

    function updateVitalLimits() {
        const option = vitalTypeOptions.find(
            (item) => item.value === vitalType.value,
        );
        vitalValue.min = String(option.min);
        vitalValue.max = String(option.max);
        vitalValue.step = String(option.step);
        vitalUnit.value = option.unit;
    }
    vitalType.addEventListener("change", updateVitalLimits);
    updateVitalLimits();

    function renderVitals(vitals) {
        vitalList.replaceChildren();
        if (!vitals.length) {
            appendEmptyState(vitalList, "No vitals recorded for this person yet.");
            return;
        }
        for (const vital of vitals) {
            const option = vitalTypeOptions.find(
                (item) => item.value === vital.vital_type,
            );
            const card = document.createElement("article");
            card.className = "record-card";
            addText(card, "h3", option?.label || vital.vital_type);
            addText(
                card,
                "p",
                `${vital.value} ${vital.unit} · ${formatRecordDate(vital.measured_at)}`,
                "muted-text",
            );
            if (vital.note) {
                addText(card, "p", vital.note);
            }
            vitalList.append(card);
        }
    }

    vitalForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        vitalSubmit.disabled = true;
        setPortalMessage(vitalMessage, "Saving vital...");
        const payload = {
            vital_type: vitalType.value,
            value: Number(vitalValue.value),
            unit: vitalUnit.value,
            measured_at: measuredAt.value,
            note: vitalNote.value.trim() || null,
            subject_member_id: subjectSelect.value
                ? Number(subjectSelect.value)
                : null,
        };
        try {
            await apiRequest("/api/v1/patients/me/vitals", {
                method: "POST",
                body: JSON.stringify(payload),
            });
            vitalForm.reset();
            setCurrentMeasurementTime();
            updateVitalLimits();
            setPortalMessage(vitalMessage, "Vital saved.");
            await refreshRecordData();
        } catch (error) {
            setPortalMessage(vitalMessage, error.message, true);
        } finally {
            vitalSubmit.disabled = false;
        }
    });

    const timelineSection = createPortalSection(
        "Health timeline",
        "Reports and vital measurements for the selected person, newest first.",
    );
    const timelineList = document.createElement("div");
    timelineList.className = "record-list";
    timelineSection.append(timelineList);

    function renderTimeline(items) {
        timelineList.replaceChildren();
        if (!items.length) {
            appendEmptyState(timelineList, "No health events to show yet.");
            return;
        }
        for (const item of items) {
            const card = document.createElement("article");
            card.className = "record-card";
            if (item.kind === "report") {
                addText(card, "span", "Report", "record-kind");
                addText(card, "h3", item.record.title);
                addText(
                    card,
                    "p",
                    `${item.record.report_type} · ${formatRecordDate(item.record.report_date)}`,
                    "muted-text",
                );
            } else {
                const option = vitalTypeOptions.find(
                    (entry) => entry.value === item.record.vital_type,
                );
                addText(card, "span", "Vital", "record-kind");
                addText(card, "h3", option?.label || item.record.vital_type);
                addText(
                    card,
                    "p",
                    `${item.record.value} ${item.record.unit} · ${formatRecordDate(item.record.measured_at)}`,
                    "muted-text",
                );
            }
            timelineList.append(card);
        }
    }

    refreshRecordData = async function refreshPatientRecordLists() {
        const subjectName = subjectSelect.value
            ? familyMembers.find(
                (member) => String(member.id) === subjectSelect.value,
            )?.name || "family member"
            : "you";
        setDashboardStatus(`Loading records for ${subjectName}...`, "info", true);
        reportList.replaceChildren();
        vitalList.replaceChildren();
        timelineList.replaceChildren();
        for (const list of [reportList, vitalList, timelineList]) {
            appendEmptyState(list, "Loading records...");
        }
        const query = new URLSearchParams({
            subject_member_id: subjectSelect.value,
        });
        try {
            const [reports, vitals, timeline] = await Promise.all([
                apiRequest(`/api/v1/patients/me/reports?${query}`),
                apiRequest(`/api/v1/patients/me/vitals?${query}`),
                apiRequest(`/api/v1/patients/me/timeline?${query}`),
            ]);
            renderReports(reports.reports);
            renderVitals(vitals.vitals);
            renderTimeline(timeline.timeline);
            setDashboardStatus(`Showing health records for ${subjectName}.`, "success");
        } catch (error) {
            for (const list of [reportList, vitalList, timelineList]) {
                list.replaceChildren();
                const message = addText(list, "p", error.message, "dashboard-error");
                message.setAttribute("role", "alert");
            }
            setDashboardStatus(error.message, "error");
        }
    };

    dashboardContent.append(
        profileSection,
        familySection,
        subjectSection,
        reportSection,
        vitalSection,
        timelineSection,
        appointmentPortal.section,
        prescriptionPortal.section,
    );
    renderPatientRiskAssessment();

    profileSave.disabled = true;
    try {
        const [profileResult] = await Promise.all([
            apiRequest("/api/v1/patients/me/profile"),
            loadFamilyMembers(),
        ]);
        if (profileResult.profile) {
            for (const [field, control] of profileFields) {
                control.value = profileResult.profile[field] || "";
            }
        }
        profileSave.disabled = false;
        await refreshRecordData();
    } catch (error) {
        profileSave.disabled = false;
        setDashboardStatus(error.message, "error");
        setPortalMessage(profileMessage, error.message, true);
    }

    try {
        const directory = await apiRequest("/api/v1/doctors");
        await appointmentPortal.setDoctors(directory.doctors);
    } catch (error) {
        appointmentPortal.setDirectoryError(error);
        await appointmentPortal.refresh();
    }
    await prescriptionPortal.refresh();
}

function createDoctorPrescriptionWorkspace(appointmentId) {
    const section = document.createElement("section");
    section.className = "history-panel doctor-prescription-section";
    addText(section, "h4", "Prescriptions for this appointment");
    const prescriptionList = document.createElement("div");
    prescriptionList.className = "record-list";
    const listMessage = createPortalMessage(section);
    section.append(prescriptionList);

    function renderPrescriptions(prescriptions) {
        prescriptionList.replaceChildren();
        const appointmentPrescriptions = prescriptions.filter(
            (prescription) => prescription.appointment_id === appointmentId,
        );
        if (!appointmentPrescriptions.length) {
            appendEmptyState(
                prescriptionList,
                "No prescription has been issued for this appointment yet.",
            );
            return;
        }
        for (const prescription of appointmentPrescriptions) {
            const card = document.createElement("article");
            card.className = "record-card";
            addText(
                card,
                "span",
                "Doctor-issued",
                "prescription-status prescription-status-issued",
            );
            addText(card, "h5", `Prescription #${prescription.id}`);
            addText(
                card,
                "p",
                `Issued ${formatRecordDate(prescription.issued_at)}`,
                "muted-text",
            );
            const detailButton = document.createElement("button");
            detailButton.className = "button button-secondary";
            detailButton.type = "button";
            detailButton.textContent = "Review issued medicines";
            const details = document.createElement("div");
            details.className = "record-detail";
            details.hidden = true;
            detailButton.addEventListener("click", async () => {
                if (details.dataset.loaded === "true" && !details.hidden) {
                    details.hidden = true;
                    detailButton.textContent = "Review issued medicines";
                    return;
                }
                detailButton.disabled = true;
                details.replaceChildren();
                addText(details, "p", "Loading issued prescription...", "muted-text");
                try {
                    const result = await apiRequest(
                        `/api/v1/doctors/me/prescriptions/${prescription.id}`,
                    );
                    details.replaceChildren();
                    for (const medicine of result.prescription.medicines) {
                        addText(
                            details,
                            "p",
                            `${medicine.medicine} · ${medicine.dose} · ${medicine.frequency}`,
                        );
                    }
                    details.hidden = false;
                    details.dataset.loaded = "true";
                    detailButton.textContent = "Hide issued medicines";
                } catch (error) {
                    details.replaceChildren();
                    const message = addText(
                        details,
                        "p",
                        error.message,
                        "dashboard-error",
                    );
                    message.setAttribute("role", "alert");
                    details.hidden = false;
                    detailButton.textContent = "Retry issued prescription";
                } finally {
                    detailButton.disabled = false;
                }
            });
            card.append(detailButton, details);
            prescriptionList.append(card);
        }
    }

    async function refreshPrescriptions() {
        setPortalMessage(listMessage, "Loading prescriptions for this appointment...");
        try {
            const result = await apiRequest("/api/v1/doctors/me/prescriptions");
            renderPrescriptions(result.prescriptions);
            setPortalMessage(listMessage, "Appointment prescriptions loaded.");
            return true;
        } catch (error) {
            prescriptionList.replaceChildren();
            const message = addText(
                prescriptionList,
                "p",
                error.message,
                "dashboard-error",
            );
            message.setAttribute("role", "alert");
            setPortalMessage(listMessage, error.message, true);
            return false;
        }
    }

    const composeSection = document.createElement("section");
    composeSection.className = "history-panel";
    addText(composeSection, "h5", "Compose an e-prescription");
    addText(
        composeSection,
        "p",
        "This prescription will be issued for the booked appointment. Verify every medicine, dose, and frequency before issuing.",
        "muted-text",
    );
    const form = document.createElement("form");
    form.className = "portal-form";
    const medicineRows = document.createElement("div");
    medicineRows.className = "medicine-rows";
    form.append(medicineRows);
    const actions = document.createElement("div");
    actions.className = "record-actions";
    const addMedicine = document.createElement("button");
    addMedicine.className = "button button-secondary";
    addMedicine.type = "button";
    addMedicine.textContent = "Add medicine";
    const issue = document.createElement("button");
    issue.className = "button button-primary";
    issue.type = "submit";
    issue.textContent = "Issue prescription";
    actions.append(addMedicine, issue);
    form.append(actions);
    const formMessage = createPortalMessage(composeSection);
    composeSection.append(form);

    const rows = [];
    function updateMedicineActions() {
        addMedicine.disabled = rows.length >= 50;
        for (const row of rows) {
            row.removeButton.disabled = rows.length <= 1;
        }
    }

    function addMedicineRow() {
        const rowElement = document.createElement("div");
        rowElement.className = "medicine-editor-row";
        const medicine = appendPortalField(
            rowElement,
            "Medicine",
            "medicine",
            {maxLength: 150, required: true},
        );
        const dose = appendPortalField(
            rowElement,
            "Dose",
            "dose",
            {maxLength: 100, required: true},
        );
        const frequency = appendPortalField(
            rowElement,
            "Frequency",
            "frequency",
            {maxLength: 100, required: true},
        );
        const remove = document.createElement("button");
        remove.className = "button button-danger";
        remove.type = "button";
        remove.textContent = "Remove medicine";
        remove.addEventListener("click", () => {
            const index = rows.findIndex((entry) => entry.element === rowElement);
            if (index >= 0) {
                rows.splice(index, 1);
            }
            rowElement.remove();
            updateMedicineActions();
        });
        rowElement.append(remove);
        medicineRows.append(rowElement);
        rows.push({element: rowElement, medicine, dose, frequency, removeButton: remove});
        updateMedicineActions();
    }

    addMedicine.addEventListener("click", addMedicineRow);
    addMedicineRow();
    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        issue.disabled = true;
        addMedicine.disabled = true;
        setPortalMessage(formMessage, "Issuing prescription...");
        const medicines = rows.map((row) => ({
            medicine: row.medicine.value.trim(),
            dose: row.dose.value.trim(),
            frequency: row.frequency.value.trim(),
        }));
        try {
            await apiRequest(
                `/api/v1/doctors/me/appointments/${appointmentId}/prescriptions`,
                {
                    method: "POST",
                    body: JSON.stringify({medicines}),
                },
            );
            const refreshed = await refreshPrescriptions();
            setPortalMessage(
                formMessage,
                refreshed
                    ? "Prescription issued and appointment list refreshed."
                    : "Prescription issued, but the list could not refresh. Reload to review it.",
                !refreshed,
            );
            form.reset();
            medicineRows.replaceChildren();
            rows.splice(0, rows.length);
            addMedicineRow();
        } catch (error) {
            setPortalMessage(formMessage, error.message, true);
        } finally {
            issue.disabled = false;
            updateMedicineActions();
        }
    });

    section.append(composeSection);
    void refreshPrescriptions();
    return section;
}

function renderDoctorAppointments(appointments) {
    dashboardContent.replaceChildren();
    const section = document.createElement("section");
    section.className = "dashboard-section";
    addText(section, "h2", "Today's appointments");
    if (!appointments.length) {
        appendEmptyState(section, "No appointments scheduled for today.");
        dashboardContent.append(section);
        return;
    }

    for (const appointment of appointments) {
        const card = document.createElement("article");
        card.className = "appointment-card";
        const start = new Date(appointment.slot.slot_start);
        const end = new Date(appointment.slot.slot_end);
        addText(card, "h3", appointment.patient.display_name);
        addText(
            card,
            "p",
            `${start.toLocaleDateString([], {month: "short", day: "numeric"})} · ${start.toLocaleTimeString([], {hour: "2-digit", minute: "2-digit"})} – ${end.toLocaleTimeString([], {hour: "2-digit", minute: "2-digit"})}`,
            "appointment-time",
        );
        addText(card, "p", appointment.patient.email, "muted-text");
        const detailButton = document.createElement("button");
        detailButton.className = "button button-secondary";
        detailButton.type = "button";
        detailButton.textContent = "View appointment details";
        const details = document.createElement("div");
        details.className = "history-panel";
        details.setAttribute("aria-live", "polite");
        details.hidden = true;
        detailButton.addEventListener("click", async () => {
            if (details.dataset.loaded === "true" && !details.hidden) {
                details.hidden = true;
                detailButton.textContent = "View appointment details";
                return;
            }
            detailButton.disabled = true;
            delete details.dataset.loaded;
            details.hidden = false;
            details.replaceChildren();
            addText(details, "p", "Loading appointment and patient history...", "muted-text");
            try {
                const result = await apiRequest(
                    `/api/v1/doctors/me/appointments/${appointment.id}/patient-history`,
                );
                renderPatientHistory(details, result.history);
                details.append(
                    createDoctorPrescriptionWorkspace(appointment.id),
                );
                details.dataset.loaded = "true";
                detailButton.textContent = "Hide appointment details";
            } catch (error) {
                details.replaceChildren();
                const message = addText(details, "p", error.message, "dashboard-error");
                message.setAttribute("role", "alert");
                detailButton.textContent = "Retry appointment details";
            } finally {
                detailButton.disabled = false;
            }
        });
        card.append(detailButton, details);
        section.append(card);
    }
    dashboardContent.append(section);
}

function renderPatientHistory(parent, history) {
    parent.replaceChildren();
    const profile = history.patient.profile;
    addText(
        parent,
        "h4",
        profile?.full_name || history.patient.email,
        "history-title",
    );
    if (profile?.date_of_birth) {
        addText(parent, "p", `Date of birth: ${profile.date_of_birth}`);
    }
    if (profile?.blood_group) {
        addText(parent, "p", `Blood group: ${profile.blood_group}`);
    }

    const reports = document.createElement("div");
    addText(reports, "h5", "Reports");
    if (history.health_history.reports.length) {
        for (const report of history.health_history.reports) {
            addText(
                reports,
                "p",
                `${report.title} · ${report.report_type} · ${report.report_date}`,
            );
        }
    } else {
        appendEmptyState(reports, "No reports on file.");
    }
    parent.append(reports);

    const vitals = document.createElement("div");
    addText(vitals, "h5", "Vitals");
    if (history.health_history.vitals.length) {
        for (const vital of history.health_history.vitals) {
            addText(
                vitals,
                "p",
                `${vital.vital_type}: ${vital.value} ${vital.unit} · ${vital.measured_at}`,
            );
        }
    } else {
        appendEmptyState(vitals, "No vitals on file.");
    }
    parent.append(vitals);
}

function renderDoctorCards(doctors) {
    const section = document.createElement("section");
    section.className = "dashboard-section";
    addText(section, "h2", "Doctor verification");
    if (!doctors.length) {
        appendEmptyState(section, "No doctor accounts to review.");
        dashboardContent.append(section);
        return;
    }

    for (const doctor of doctors) {
        const card = document.createElement("article");
        card.className = "doctor-card";
        const label = doctor.is_verified ? "Verified" : "Pending verification";
        addText(card, "h3", doctor.email);
        addText(card, "p", label, doctor.is_verified ? "status-verified" : "status-pending");
        if (doctor.verified_at) {
            addText(card, "p", `Verified ${new Date(doctor.verified_at).toLocaleString()}`);
        }
        const button = document.createElement("button");
        button.className = doctor.is_verified ? "button button-secondary" : "button button-primary";
        button.type = "button";
        button.textContent = doctor.is_verified ? "Revoke verification" : "Verify doctor";
        button.addEventListener("click", async () => {
            const confirmation = doctor.is_verified
                ? `Revoke verification for ${doctor.email}? This will block verified-doctor tools.`
                : `Verify ${doctor.email}? This will grant access to verified-doctor tools.`;
            if (!window.confirm(confirmation)) {
                return;
            }
            button.disabled = true;
            setDashboardStatus(`Updating verification for ${doctor.email}...`, "info", true);
            try {
                await apiRequest(`/api/v1/admin/doctors/${doctor.id}/verification`, {
                    method: "PATCH",
                    body: JSON.stringify({verified: !doctor.is_verified}),
                });
                const refreshed = await loadAdminDashboard(
                    `${doctor.email} verification was updated and the dashboard was refreshed.`,
                );
                if (!refreshed) {
                    setDashboardStatus(
                        `Verification for ${doctor.email} was updated, but the dashboard could not refresh. Reload to confirm the current state.`,
                        "error",
                    );
                }
            } catch (error) {
                setDashboardStatus(error.message, "error");
                button.disabled = false;
            }
        });
        card.append(button);
        section.append(card);
    }
    dashboardContent.append(section);
}

async function loadDoctorDashboard() {
    setDashboardStatus("Loading today's appointments...", "info", true);
    dashboardMetrics.replaceChildren();
    try {
        const result = await apiRequest("/api/v1/doctors/me/dashboard");
        renderDoctorAppointments(result.dashboard.appointments);
        renderMetrics([["Appointments today", result.dashboard.appointments.length]]);
        setDashboardStatus(`Schedule for ${result.dashboard.date}.`, "success");
    } catch (error) {
        dashboardContent.replaceChildren();
        const message = addText(dashboardContent, "p", error.message, "dashboard-error");
        message.setAttribute("role", "alert");
        setDashboardStatus(error.message, "error");
    }
}

async function loadAdminDashboard(successMessage = "") {
    setDashboardStatus("Loading administration overview...", "info", true);
    dashboardMetrics.replaceChildren();
    dashboardContent.replaceChildren();
    try {
        const [dashboardResult, doctorsResult] = await Promise.all([
            apiRequest("/api/v1/admin/dashboard"),
            apiRequest("/api/v1/admin/doctors"),
        ]);
        const metrics = dashboardResult.dashboard;
        renderMetrics([
            ["Active users", metrics.active_users],
            ["Patients", metrics.patients],
            ["Doctors", metrics.doctors],
            ["Verified doctors", metrics.verified_doctors],
            ["Pending verification", metrics.pending_doctor_verifications],
            ["Appointments today", metrics.appointments_today],
        ]);
        renderDoctorCards(doctorsResult.doctors);
        setDashboardStatus(
            successMessage || `Administration overview for ${metrics.date}.`,
            "success",
        );
        return true;
    } catch (error) {
        dashboardContent.replaceChildren();
        const message = addText(dashboardContent, "p", error.message, "dashboard-error");
        message.setAttribute("role", "alert");
        setDashboardStatus(error.message, "error");
        return false;
    }
}

async function showDashboard(user) {
    dashboardContent.replaceChildren();
    dashboardMetrics.replaceChildren();
    dashboard.hidden = false;
    navActions.hidden = true;
    workspaceActions.hidden = false;
    publicSections.forEach((section) => {
        section.hidden = true;
    });
    const roleLabels = {
        patient: "Patient",
        doctor: "Doctor",
        admin: "Admin",
    };
    workspaceIdentity.textContent = roleLabels[user.role] || "Workspace";
    if (user.role === "patient") {
        dashboardRole.textContent = "Patient workspace";
        dashboardTitle.textContent = "Your health information";
        dashboardSubtitle.textContent =
            "Optional, informational screening-pattern estimate for your own health.";
        setDashboardStatus(
            "Your profile, records, and family information are private to your account.",
            "info",
        );
        await loadPatientPortal();
    } else if (user.role === "doctor") {
        dashboardRole.textContent = "Doctor workspace";
        dashboardTitle.textContent = "Today's care";
        dashboardSubtitle.textContent = "Appointments and patient history for your care visits.";
        if (!user.is_verified) {
            setDashboardStatus(
                "Your doctor account is awaiting administrator verification.",
                "pending",
            );
            appendEmptyState(dashboardContent, "Dashboard access opens after verification.");
            return;
        }
        await loadDoctorDashboard();
    } else {
        dashboardRole.textContent = "Admin workspace";
        dashboardTitle.textContent = "Clinic overview";
        dashboardSubtitle.textContent = "Monitor activity and review doctor accounts.";
        await loadAdminDashboard();
    }
}

function logOut() {
    localStorage.removeItem("swasthsetu_access_token");
    dashboard.hidden = true;
    publicSections.forEach((section) => {
        section.hidden = false;
    });
    navActions.hidden = false;
    workspaceActions.hidden = true;
    dashboardMetrics.replaceChildren();
    dashboardContent.replaceChildren();
    apiStatus.textContent = "You have been logged out.";
    document.querySelector("#login-button").focus();
}

async function checkApi() {
    try {
        const response = await fetch("/api/v1/health");
        const body = await response.json();
        if (!response.ok || !body.success) {
            throw new Error("The service is temporarily unavailable.");
        }
        apiStatus.textContent = "SwasthSetu service is available.";
    } catch (_error) {
        apiStatus.textContent = "Could not connect to the SwasthSetu service.";
    }
}

document.querySelector("#login-button").addEventListener("click", () => {
    openAuth("login");
});
document.querySelector("#register-button").addEventListener("click", () => {
    openAuth("register");
});
document.querySelector("#hero-register").addEventListener("click", () => {
    openAuth("register");
});
document.querySelector("#patient-signup").addEventListener("click", () => {
    openAuth("register");
});
document.querySelector("#logout-button").addEventListener("click", logOut);
document.querySelector("#auth-close").addEventListener("click", () => {
    dialog.close();
});
dialog.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
        event.preventDefault();
        dialog.close();
    }
});

form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const registering = authMode === "register";
    const endpoint = registering
        ? "/api/v1/auth/register"
        : "/api/v1/auth/login";
    authSubmit.disabled = true;
    setAuthMessage(
        registering ? "Creating your account..." : "Signing you in...",
        "info",
    );

    try {
        const response = await fetch(endpoint, {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({
                email: emailInput.value.trim(),
                password: passwordInput.value,
            }),
        });
        const body = await response.json();
        if (!response.ok || !body.success) {
            setAuthMessage(body.error?.message || "The request could not be completed.", "error");
            return;
        }
        if (!registering) {
            localStorage.setItem("swasthsetu_access_token", body.data.access_token);
            dialog.close();
            await showDashboard(body.data.user);
        } else {
            authMode = "login";
            authTitle.textContent = "Sign in";
            authDescription.textContent =
                "Your patient account is ready. Sign in to continue.";
            authSubmit.textContent = "Login";
            passwordInput.value = "";
            passwordInput.autocomplete = "current-password";
            setAuthMessage(
                "Account created. Sign in with your new credentials.",
                "success",
            );
        }
    } catch (error) {
        setAuthMessage(
            error.message || "Cannot reach the SwasthSetu service.",
            "error",
        );
    } finally {
        authSubmit.disabled = false;
    }
});

document.addEventListener("DOMContentLoaded", async () => {
    await checkApi();
    if (!accessToken()) {
        return;
    }
    try {
        const result = await apiRequest("/api/v1/auth/me");
        await showDashboard(result.user);
    } catch (_error) {
        localStorage.removeItem("swasthsetu_access_token");
        apiStatus.textContent = "Your session expired. Please sign in again.";
    }
});
