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

function accessToken() {
    return localStorage.getItem("swasthsetu_access_token");
}

async function apiRequest(path, options = {}) {
    const headers = {...options.headers};
    if (accessToken()) {
        headers.Authorization = `Bearer ${accessToken()}`;
    }
    if (options.body) {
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
    dashboardContent.replaceChildren();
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
            "Your answers are processed for this request only and are not saved.",
            "info",
        );
        renderPatientRiskAssessment();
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
