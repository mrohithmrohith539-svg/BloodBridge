/**
 * BloodBridge Client-Side Interactions & Form Validation
 */
document.addEventListener("DOMContentLoaded", () => {
  // 1. Bootstrap 5 client-side validation
  const forms = document.querySelectorAll(".needs-validation");
  forms.forEach((form) => {
    form.addEventListener(
      "submit",
      (event) => {
        if (!form.checkValidity()) {
          event.preventDefault();
          event.stopPropagation();
        }
        form.classList.add("was-validated");
      },
      false
    );
  });

  // 2. Prevent future date selection on last donation date inputs
  const donationDateInput = document.getElementById("last_donation_date");
  if (donationDateInput) {
    const today = new Date().toISOString().split("T")[0];
    donationDateInput.setAttribute("max", today);
  }

  // 3. Populate "Request Connection" modal on Find Donors page
  const connectModal = document.getElementById("connectDonorModal");
  if (connectModal) {
    connectModal.addEventListener("show.bs.modal", (event) => {
      const trigger = event.relatedTarget;
      if (!trigger) return;
      const donorId = trigger.getAttribute("data-donor-id") || "";
      const donorName = trigger.getAttribute("data-donor-name") || "Verified Donor";
      const bloodGroup = trigger.getAttribute("data-blood-group") || "";
      const city = trigger.getAttribute("data-city") || "";

      const idInput = connectModal.querySelector("#modalDonorId");
      const nameLabel = connectModal.querySelector("#modalDonorLabel");
      const bgSelect = connectModal.querySelector("#modalBloodGroup");
      const cityInput = connectModal.querySelector("#modalCity");

      if (idInput) idInput.value = donorId;
      if (nameLabel) nameLabel.textContent = `${donorName} (${bloodGroup} • ${city})`;
      if (bgSelect && bloodGroup) bgSelect.value = bloodGroup;
      if (cityInput && city) cityInput.value = city;
    });
  }

  // 4. Smooth counter animation for live KPI numbers
  const counters = document.querySelectorAll("[data-countup]");
  counters.forEach((el) => {
    const target = parseInt(el.getAttribute("data-countup") || "0", 10);
    if (isNaN(target) || target <= 0) return;
    let current = 0;
    const steps = 24;
    const increment = Math.max(1, Math.ceil(target / steps));
    const timer = setInterval(() => {
      current += increment;
      if (current >= target) {
        el.textContent = String(target);
        clearInterval(timer);
      } else {
        el.textContent = String(current);
      }
    }, 22);
  });

  // 5. Admin table quick search filter
  const adminDonorSearch = document.getElementById("adminDonorFilter");
  if (adminDonorSearch) {
    adminDonorSearch.addEventListener("input", (e) => {
      const term = e.target.value.trim().toLowerCase();
      document.querySelectorAll("#adminDonorsTable tbody tr").forEach((row) => {
        const text = row.textContent.toLowerCase();
        row.style.display = text.includes(term) ? "" : "none";
      });
    });
  }
});
