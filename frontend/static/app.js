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
            `${start.toLocaleTimeString([], {hour: "2-digit", minute: "2-digit"})} – ${end.toLocaleTimeString([], {hour: "2-digit", minute: "2-digit"})}`,
            "appointment-time",
        );
        addText(card, "p", appointment.patient.email, "muted-text");
        const history = document.createElement("div");
        history.className = "history-panel";
        history.setAttribute("aria-live", "polite");
        const historyButton = document.createElement("button");
        historyButton.className = "button button-secondary";
        historyButton.type = "button";
        historyButton.textContent = "View patient history";
        historyButton.addEventListener("click", async () => {
            historyButton.disabled = true;
            history.replaceChildren();
            addText(history, "p", "Loading patient history...", "muted-text");
            try {
                const result = await apiRequest(
                    `/api/v1/doctors/me/appointments/${appointment.id}/patient-history`,
                );
                renderPatientHistory(history, result.history);
            } catch (error) {
                history.replaceChildren();
                const message = addText(history, "p", error.message, "dashboard-error");
                message.setAttribute("role", "alert");
            } finally {
                historyButton.disabled = false;
            }
        });
        card.append(historyButton, history);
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
            button.disabled = true;
            setDashboardStatus(`Updating verification for ${doctor.email}...`, "info", true);
            try {
                await apiRequest(`/api/v1/admin/doctors/${doctor.id}/verification`, {
                    method: "PATCH",
                    body: JSON.stringify({verified: !doctor.is_verified}),
                });
                await loadAdminDashboard();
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
        setDashboardStatus(error.message, "error");
    }
}

async function loadAdminDashboard() {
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
        setDashboardStatus(`Administration overview for ${metrics.date}.`, "success");
    } catch (error) {
        dashboardContent.replaceChildren();
        setDashboardStatus(error.message, "error");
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
