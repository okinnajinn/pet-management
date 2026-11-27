"use strict";

document.querySelectorAll("[data-breed-filter]").forEach((form) => {
    const species = form.elements.species_id;
    const breed = form.elements.breed_id;
    const filterBreeds = () => {
        for (const option of breed.options) {
            const unavailable = Boolean(option.dataset.species && species.value &&
                option.dataset.species !== species.value);
            option.hidden = unavailable;
            option.disabled = unavailable;
            if (unavailable && option.selected) breed.value = "";
        }
    };
    species.addEventListener("change", filterBreeds);
    filterBreeds();
});

document.querySelectorAll("[data-event-form]").forEach((form) => {
    const type = form.elements.event_type;
    const vaccine = form.elements.vaccine_name;
    const updateVaccine = () => {
        const vaccination = type.value === "vaccination";
        vaccine.required = vaccination;
        vaccine.disabled = !vaccination;
        vaccine.closest("label").hidden = !vaccination;
    };
    type.addEventListener("change", updateVaccine);
    updateVaccine();
});

document.querySelectorAll("form[data-confirm]").forEach((form) => {
    form.addEventListener("submit", (event) => {
        if (!window.confirm(form.dataset.confirm)) event.preventDefault();
    });
});
