// Checks done in the browser before a form is sent.
// The server checks everything again (helpers.py), because JavaScript can be turned off.

// 1. Required fields: every field with data-required must be filled
document.querySelectorAll(".check-form").forEach(function (form) {
    form.addEventListener("submit", function (e) {
        let errorBox = form.querySelector(".form-error");
        let messages = [];
        form.querySelectorAll("[data-required]").forEach(function (field) {
            field.classList.remove("invalid");
            if (!field.value.trim()) {
                messages.push(field.dataset.required);
                field.classList.add("invalid");
            }
        });
        if (messages.length > 0) {
            e.preventDefault();
            errorBox.textContent = messages.join(" ");
        } else {
            errorBox.textContent = "";
        }
    });
});

// 2. Photo: refuse files bigger than 2 MB before uploading them
let photo = document.getElementById("photo");
if (photo) {
    photo.addEventListener("change", function () {
        let file = photo.files[0];
        if (file && file.size > 2 * 1024 * 1024) {
            alert("The photo is too big (2 MB maximum).");
            photo.value = "";
        }
    });
}

// 3. Ask for confirmation before reject / returned
document.querySelectorAll("[data-confirm]").forEach(function (button) {
    button.addEventListener("click", function (e) {
        if (!confirm(button.dataset.confirm)) {
            e.preventDefault();
        }
    });
});
