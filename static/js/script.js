/* ==========================================================================
   EmpManager - small UI helpers (no framework, plain JavaScript)
   ========================================================================== */
document.addEventListener("DOMContentLoaded", () => {
    // ---- Mobile sidebar toggle ----
    const sidebar = document.getElementById("sidebar");
    const backdrop = document.getElementById("sidebarBackdrop");
    const toggle = document.getElementById("sidebarToggle");
    const closeSidebar = () => { sidebar?.classList.remove("show"); backdrop?.classList.remove("show"); };
    toggle?.addEventListener("click", () => { sidebar.classList.add("show"); backdrop.classList.add("show"); });
    backdrop?.addEventListener("click", closeSidebar);

    // ---- Delete confirmation: any button with data-delete-url opens the modal ----
    const modalEl = document.getElementById("confirmDeleteModal");
    if (modalEl) {
        const modal = new bootstrap.Modal(modalEl);
        const form = document.getElementById("confirmDeleteForm");
        const nameEl = document.getElementById("confirmDeleteName");
        document.querySelectorAll("[data-delete-url]").forEach((btn) => {
            btn.addEventListener("click", () => {
                form.action = btn.dataset.deleteUrl;
                nameEl.textContent = btn.dataset.deleteName || "this record";
                modal.show();
            });
        });
    }

    // ---- Auto-hide flash messages after 5 seconds ----
    document.querySelectorAll("[data-autodismiss]").forEach((alert) => {
        setTimeout(() => bootstrap.Alert.getOrCreateInstance(alert).close(), 5000);
    });

    // ---- Submit the filter form as soon as a dropdown changes ----
    document.querySelectorAll("select[data-autosubmit]").forEach((select) => {
        select.addEventListener("change", () => select.form.submit());
    });

    // ---- Bootstrap tooltips ----
    document.querySelectorAll('[data-bs-toggle="tooltip"]').forEach((el) => new bootstrap.Tooltip(el));

    // ---- Show / hide password ----
    document.querySelectorAll("[data-toggle-password]").forEach((btn) => {
        btn.addEventListener("click", () => {
            const input = document.querySelector(btn.dataset.togglePassword);
            const show = input.type === "password";
            input.type = show ? "text" : "password";
            btn.innerHTML = `<i class="bi bi-eye${show ? "-slash" : ""}"></i>`;
        });
    });

    // ---- Date inputs: joining date / DOB can't be in the future ----
    const today = new Date().toISOString().split("T")[0];
    document.querySelectorAll("[data-max-today], #date_of_birth").forEach((input) => { input.max = today; });

    // ---- Client-side validation (the server validates again - never trust the browser) ----
    document.querySelectorAll("form.needs-validation").forEach((form) => {
        form.addEventListener("submit", (event) => {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
                form.querySelector(":invalid")?.focus();
            } else {
                // Prevent double submissions
                form.querySelectorAll('button[type="submit"]').forEach((b) => {
                    b.disabled = true;
                    b.insertAdjacentHTML("afterbegin", '<span class="spinner-border spinner-border-sm me-2"></span>');
                });
            }
            form.classList.add("was-validated");
        });
    });
});

/* Called from dashboard.html with data rendered by Flask */
function renderDashboardCharts(deptLabels, deptData, genderLabels, genderData) {
    if (typeof Chart === "undefined") return; // CDN not reachable - page still works
    Chart.defaults.font.family = "Inter, system-ui, sans-serif";
    Chart.defaults.color = "#64748b";

    const deptCanvas = document.getElementById("departmentChart");
    if (deptCanvas) {
        new Chart(deptCanvas, {
            type: "bar",
            data: {
                labels: deptLabels,
                datasets: [{
                    label: "Employees",
                    data: deptData,
                    backgroundColor: "rgba(37, 99, 235, .85)",
                    hoverBackgroundColor: "#0b1f44",
                    borderRadius: 8,
                    maxBarThickness: 46,
                }],
            },
            options: {
                maintainAspectRatio: false,
                plugins: { legend: { display: false } },
                scales: {
                    y: { beginAtZero: true, ticks: { precision: 0 }, grid: { color: "#eef2f7" } },
                    x: { grid: { display: false } },
                },
            },
        });
    }

    const genderCanvas = document.getElementById("genderChart");
    if (genderCanvas) {
        new Chart(genderCanvas, {
            type: "doughnut",
            data: {
                labels: genderLabels,
                datasets: [{ data: genderData, backgroundColor: ["#2563eb", "#0b1f44", "#93c5fd"], borderWidth: 0 }],
            },
            options: {
                maintainAspectRatio: false,
                cutout: "65%",
                plugins: { legend: { position: "bottom", labels: { usePointStyle: true, padding: 16 } } },
            },
        });
    }
}
