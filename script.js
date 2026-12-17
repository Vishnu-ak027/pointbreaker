// Bootstrap form validation + password confirmation check
document.querySelectorAll(".needs-validation").forEach(function (form) {
  form.addEventListener("submit", function (event) {
    var pw = document.getElementById("password");
    var cf = document.getElementById("confirm");
    if (pw && cf) {
      cf.setCustomValidity(pw.value !== cf.value ? "Passwords do not match" : "");
    }
    if (!form.checkValidity()) {
      event.preventDefault();
      event.stopPropagation();
    }
    form.classList.add("was-validated");
  });
});
