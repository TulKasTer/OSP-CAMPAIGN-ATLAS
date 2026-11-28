(function () {
    "use strict";

    // 1. Confirmation Modal for all [data-confirm] forms/buttons
    const modal = document.getElementById("atlas-confirm-modal");
    const msgEl = document.getElementById("atlas-confirm-message");
    const cancelBtn = document.getElementById("atlas-confirm-cancel");
    const okBtn = document.getElementById("atlas-confirm-ok");
    let pendingAction = null;

    document.addEventListener("click", function (e) {
        const trigger = e.target.closest("[data-confirm]");
        if (!trigger || trigger.disabled || !modal || !msgEl) return;
        e.preventDefault();
        e.stopPropagation();
        msgEl.textContent = trigger.getAttribute("data-confirm");
        modal.classList.add("open");
        pendingAction = function () {
            if (trigger.tagName === "A") {
                window.location.href = trigger.href;
                return;
            }
            const form = trigger.form || trigger.closest("form");
            if (form) {
                if (trigger.name && !form.querySelector('input[type="hidden"][data-injected-btn="1"]')) {
                    const hidden = document.createElement("input");
                    hidden.type = "hidden";
                    hidden.name = trigger.name;
                    hidden.value = trigger.value;
                    hidden.setAttribute("data-injected-btn", "1");
                    form.appendChild(hidden);
                }
                form.submit();
            }
        };
    }, true);

    if (cancelBtn && modal) {
        cancelBtn.addEventListener("click", function () {
            modal.classList.remove("open");
            pendingAction = null;
        });
    }
    if (okBtn && modal) {
        okBtn.addEventListener("click", function () {
            modal.classList.remove("open");
            if (pendingAction) {
                const fn = pendingAction;
                pendingAction = null;
                fn();
            }
        });
    }

    // 2. Categorical Dropdown + "Other (specify) - {Text}" toggle
    function syncOtherInput(selectEl) {
        const targetId = selectEl.getAttribute("data-other-input");
        if (!targetId) return;
        const inputEl = document.getElementById(targetId);
        if (!inputEl) return;
        const low = (selectEl.value || "").toLowerCase();
        const needsSpec = (
            low === "other (specify)" ||
            low.includes("other vector - specify") ||
            low.endsWith("- specify") ||
            low.includes("(specify variant)")
        );
        inputEl.style.display = needsSpec ? "block" : "none";
        inputEl.disabled = !needsSpec;
        inputEl.required = needsSpec;
    }

    document.querySelectorAll(".atlas-cat-select").forEach(function (sel) {
        syncOtherInput(sel);
        sel.addEventListener("change", function () {
            syncOtherInput(sel);
        });
    });

    // 3. Multi-taxonomy dynamic custom "Other (specify)" slots
    document.addEventListener("click", function (e) {
        const btn = e.target.closest(".atlas-add-other-btn");
        if (!btn) return;
        const fieldName = btn.getAttribute("data-field-name");
        const container = btn.previousElementSibling;
        if (!container) return;
        const slot = document.createElement("div");
        slot.className = "atlas-other-slot";
        const input = document.createElement("input");
        input.type = "text";
        input.name = fieldName + "_other";
        input.placeholder = "Other (specify) details...";
        slot.appendChild(input);
        container.appendChild(slot);
        input.focus();
    });

    // 4. Help / Cheatsheet Modal triggers (DOM-safe without raw HTML interpolation)
    const helpModal = document.getElementById("atlas-help-modal");
    const helpTitle = document.getElementById("atlas-help-title");
    const helpBody = document.getElementById("atlas-help-body");
    const helpClose = document.getElementById("atlas-help-close");

    function appendHelpLine(parent, labelText, valueText, asCode) {
        const p = document.createElement("p");
        const strong = document.createElement("strong");
        strong.textContent = labelText + " ";
        p.appendChild(strong);
        if (asCode) {
            const code = document.createElement("code");
            code.textContent = valueText;
            p.appendChild(code);
        } else {
            p.appendChild(document.createTextNode(valueText));
        }
        parent.appendChild(p);
    }

    document.addEventListener("click", function (e) {
        if (!helpModal || !helpTitle || !helpBody) return;
        const helpTrigger = e.target.closest("[data-help-title]");
        if (helpTrigger) {
            helpTitle.textContent = helpTrigger.getAttribute("data-help-title") || "";
            helpBody.innerHTML = "";
            appendHelpLine(helpBody, "Definition:", helpTrigger.getAttribute("data-help-def") || "", false);
            appendHelpLine(helpBody, "Valid Values:", helpTrigger.getAttribute("data-help-vals") || "", false);
            appendHelpLine(helpBody, "Example:", helpTrigger.getAttribute("data-help-ex") || "", true);
            helpModal.classList.add("open");
            return;
        }
        const sheetBtn = e.target.closest("[data-open-cheatsheet]");
        if (sheetBtn) {
            const tpl = document.getElementById("cheatsheet-modal-content");
            if (tpl) {
                helpTitle.textContent = "Coding Reference Cheatsheet";
                helpBody.innerHTML = tpl.innerHTML;
                helpModal.classList.add("open");
            }
        }
    });

    if (helpClose && helpModal) {
        helpClose.addEventListener("click", function () {
            helpModal.classList.remove("open");
        });
    }
})();
