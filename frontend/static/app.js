const apiStatus = document.querySelector("#api-status");
const dialog = document.querySelector("#auth-dialog");
const form = document.querySelector("#auth-form");
const authTitle = document.querySelector("#auth-title");
const authSubmit = document.querySelector("#auth-submit");
const formMessage = document.querySelector("#form-message");
let authMode = "login";

async function checkApi() {
    try {
        const response = await fetch("/api/v1/health");
        const body = await response.json();
        apiStatus.textContent = body.success
            ? "Backend is healthy."
            : "Backend is unavailable.";
    } catch (_error) {
        apiStatus.textContent = "Cannot reach the backend.";
    }
}

function openAuth(mode) {
    authMode = mode;
    authTitle.textContent = mode === "register" ? "Create patient account" : "Patient login";
    authSubmit.textContent = mode === "register" ? "Create account" : "Login";
    formMessage.textContent = "";
    dialog.showModal();
}

document.querySelector("#login-button").addEventListener("click", () => openAuth("login"));
document.querySelector("#register-button").addEventListener("click", () => openAuth("register"));
document.querySelector("#hero-register").addEventListener("click", () => openAuth("register"));

form.addEventListener("submit", async (event) => {
    event.preventDefault();
    formMessage.textContent = "Please wait...";
    const email = document.querySelector("#email").value;
    const password = document.querySelector("#password").value;
    const endpoint = authMode === "register" ? "/api/v1/auth/register" : "/api/v1/auth/login";

    try {
        const response = await fetch(endpoint, {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({email, password}),
        });
        const body = await response.json();
        if (!response.ok) {
            formMessage.textContent = body.error?.message || "Request failed.";
            return;
        }
        if (authMode === "login") {
            localStorage.setItem("swasthsetu_access_token", body.data.access_token);
            formMessage.textContent = "Login successful.";
        } else {
            formMessage.textContent = "Account created. You can now login.";
        }
    } catch (_error) {
        formMessage.textContent = "Cannot reach the backend.";
    }
});

checkApi();
