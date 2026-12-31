/* EthoPipe & The Transparency Project — Zero-Dependency Portal Controller (v0.3.0) */
(function () {
  "use strict";

  const PROHIBITED_WORDS = [
    "stubborn", "angry", "spiteful", "vicious", "mean",
    "happy", "sad", "frustrated", "guilty",
  ];
  const PROHIBITED_RE = new RegExp(`\\b(${PROHIBITED_WORDS.join("|")})\\b`, "gi");

  function initMobileDrawer() {
    const openBtn = document.querySelector("[data-drawer-open]");
    const drawer = document.querySelector("[data-mobile-drawer]");
    const closeBtn = document.querySelector("[data-drawer-close]");
    if (!openBtn || !drawer || typeof drawer.showModal !== "function") return;

    const sheet = drawer.querySelector(".drawer-sheet");

    function closeDrawer() {
      if (drawer.open) drawer.close();
    }

    openBtn.addEventListener("click", () => {
      if (drawer.open) return;
      drawer.showModal();
      openBtn.setAttribute("aria-expanded", "true");
    });

    if (closeBtn) closeBtn.addEventListener("click", closeDrawer);

    drawer.addEventListener("click", (event) => {
      if (sheet && !sheet.contains(event.target)) {
        closeDrawer();
      }
    });

    drawer.addEventListener("close", () => {
      openBtn.setAttribute("aria-expanded", "false");
      openBtn.focus();
    });

    drawer.querySelectorAll("a").forEach((link) => {
      link.addEventListener("click", closeDrawer);
    });
  }

  function initSocialStrip() {
    const mounts = document.querySelectorAll("[data-social-strip]");
    if (!mounts.length) return;
    const links = [
      { label: "GitHub", href: "https://github.com/sothiss" },
      { label: "ORCID", href: "https://orcid.org/0009-0003-0048-8982" },
      { label: "Zenodo (EthoPipe)", href: "https://doi.org/10.5281/zenodo.21211371" },
      { label: "Zenodo (CanidFold)", href: "https://doi.org/10.5281/zenodo.25821298" },
      { label: "Hugging Face", href: "https://huggingface.co/datasets/Sothiss/canidfold" },
      { label: "Kaggle", href: "https://www.kaggle.com/aliceseverigoncalves" },
      { label: "ModelArchive", href: "https://modelarchive.org/doi/10.5452/ma-zsjq7" },
      { label: "DEV.to", href: "https://dev.to/sothiss" },
      { label: "CoderLegion", href: "https://coderlegion.com/user/sothiss" },
      { label: "Patreon", href: "https://patreon.com/sothiss" },
      { label: "thanks.dev", href: "https://thanks.dev/u/gh/sothiss" },
    ];
    mounts.forEach((mount) => {
      mount.textContent = "";
      const prefix = document.createElement("span");
      prefix.className = "meta-label";
      prefix.textContent = "Profiles & Provenance:";
      mount.appendChild(prefix);
      links.forEach((item) => {
        const a = document.createElement("a");
        a.className = "social-pill";
        a.href = item.href;
        a.target = "_blank";
        a.rel = "noopener noreferrer";
        a.textContent = `${item.label} \u2197`;
        mount.appendChild(a);
      });
    });
  }

  function initHeartbeat() {
    const el = document.getElementById("telemetry-bpm-counter");
    if (!el) return;
    window.setInterval(() => {
      const bpm = (72 + (Math.random() * 6 - 3)).toFixed(1);
      el.textContent = `${bpm} BPM`;
    }, 3000);
  }

  function initDiffInspector() {
    const tabs = document.querySelectorAll("[data-diff-tab]");
    if (!tabs.length) return;
    tabs.forEach((btn) => {
      btn.addEventListener("click", () => {
        const target = btn.getAttribute("data-diff-tab");
        tabs.forEach((tab) => {
          const active = tab === btn;
          tab.classList.toggle("is-active", active);
          tab.setAttribute("aria-selected", String(active));
        });
        document.querySelectorAll("[data-diff-panel]").forEach((panel) => {
          panel.classList.toggle(
            "hidden",
            panel.getAttribute("data-diff-panel") !== target
          );
        });
      });
    });
  }

  function initPipelineControls() {
    const copyBtn = document.getElementById("copySnippetBtn");
    const codeEl = document.getElementById("coreModelCode");
    if (copyBtn && codeEl) {
      copyBtn.addEventListener("click", () => {
        if (!navigator.clipboard) return;
        navigator.clipboard.writeText(codeEl.textContent || "").then(() => {
          const label = copyBtn.querySelector("[data-copy-label]");
          if (!label) return;
          const prev = label.textContent;
          label.textContent = "Copied!";
          window.setTimeout(() => { label.textContent = prev; }, 1600);
        });
      });
    }

    const simBtn = document.getElementById("runSimBtn");
    const feedback = document.getElementById("simFeedback");
    if (simBtn && feedback) {
      simBtn.addEventListener("click", () => {
        simBtn.disabled = true;
        feedback.classList.remove("hidden");
        feedback.textContent = "Streaming through SQLite Star Schema...";
        window.setTimeout(() => {
          feedback.textContent = "2,400 records validated & indexed in 16.4ms";
          simBtn.disabled = false;
        }, 550);
      });
    }
  }

  function initEthopipeSandbox() {
    const root = document.getElementById("ethopipe-sandbox");
    if (!root) return;

    const fields = {
      obsId: document.getElementById("sb-obs-id"),
      subjectId: document.getElementById("sb-subject-id"),
      dogSize: document.getElementById("sb-dog-size"),
      behavior: document.getElementById("sb-behavior"),
      intensity: document.getElementById("sb-intensity"),
      hr: document.getElementById("sb-hr"),
      rr: document.getElementById("sb-rr"),
      temp: document.getElementById("sb-temp"),
      cortisol: document.getElementById("sb-cortisol"),
      notes: document.getElementById("sb-notes"),
    };
    const statusEl = document.getElementById("sb-status");
    const outputEl = document.getElementById("sb-output");
    const copyJsonBtn = document.getElementById("sb-copy-json");

    const PRESETS = {
      valid: {
        obsId: "obs-v030-001", subjectId: "CANIS-SUBJ-8821", dogSize: "Standard",
        behavior: "Play Bow", intensity: "High", hr: 112, rr: 24, temp: 38.8,
        cortisol: 165.0, notes: "Forelimbs lowered, tail relaxed, ears forward.",
      },
      anthropomorphic: {
        obsId: "obs-debias-002", subjectId: "CANIS-SUBJ-4019", dogSize: "Standard",
        behavior: "Licking Lips (of another)", intensity: "Moderate", hr: 128, rr: 28,
        temp: 39.0, cortisol: 410.5,
        notes: "Dog looked guilty and stubborn near fence, giving a mean stare.",
      },
      giantHr: {
        obsId: "obs-clamp-003", subjectId: "CANIS-GIANT-09", dogSize: "Giant",
        behavior: "Standing", intensity: "Low", hr: 145, rr: 22, temp: 38.6,
        cortisol: 190.0, notes: "Subject stationary during kennel check.",
      },
      zeroRr: {
        obsId: "obs-sensor-004", subjectId: "CANIS-TOY-12", dogSize: "Toy",
        behavior: "Lying", intensity: "Low", hr: 118, rr: 0, temp: 38.4,
        cortisol: 95.0, notes: "Resting telemetry dropout on respiratory channel.",
      },
    };

    function validateAndRender(stripMode) {
      const errors = [];
      const obsId = (fields.obsId.value || "").trim();
      const subjectId = (fields.subjectId.value || "").trim();
      const dogSize = fields.dogSize.value;
      const behavior = fields.behavior.value;
      const intensity = fields.intensity.value;
      const hr = Number(fields.hr.value);
      const rr = Number(fields.rr.value);
      const temp = Number(fields.temp.value);
      const cortisol = Number(fields.cortisol.value);
      const rawNotes = fields.notes.value || "";

      if (!obsId) errors.push("ObservationID is required.");
      if (!subjectId) errors.push("SubjectID is required.");
      if (!Number.isInteger(hr) || hr < 30 || hr > 250) {
        errors.push(`HeartRate_BPM=${hr} violates global canine bounds [30, 250].`);
      } else if (dogSize === "Toy" && (hr < 80 || hr > 200)) {
        errors.push(`HeartRate_BPM=${hr} out of bounds for Toy breed (80-200 BPM).`);
      } else if (dogSize === "Giant" && (hr < 40 || hr > 110)) {
        errors.push(`HeartRate_BPM=${hr} out of bounds for Giant breed (40-110 BPM).`);
      }
      if (!Number.isInteger(rr) || rr < 6 || rr > 200) {
        errors.push(`RespRate_BPM=${rr} violates PubMed-aligned bounds [6, 200].`);
      }
      if (Number.isNaN(temp) || temp < 36.0 || temp > 41.5) {
        errors.push(`BodyTemp_C=${temp} violates bounds [36.0, 41.5] C.`);
      }
      if (Number.isNaN(cortisol) || cortisol < 0.0 || cortisol > 1000.0) {
        errors.push(`Cortisol_nmolL=${cortisol} violates bounds [0.0, 1000.0] nmol/L.`);
      }

      const foundWords = [...new Set((rawNotes.match(PROHIBITED_RE) || []).map((w) => w.toLowerCase()))];
      const cleanedNotes = rawNotes.replace(PROHIBITED_RE, "").replace(/\s+/g, " ").trim();
      if (!stripMode && foundWords.length > 0) {
        errors.push(
          `Subjective/anthropomorphic term(s) rejected by model validator: [${foundWords.join(", ")}]. Use "Strip via Parser" to de-bias.`
        );
      }

      if (errors.length > 0) {
        statusEl.className = "sandbox-status is-error";
        statusEl.textContent = `422 QUARANTINED // ${errors.join(" | ")}`;
        outputEl.textContent = JSON.stringify(
          {
            status: "rejected",
            validation_errors: errors,
            stripped_terms_detected: foundWords,
          },
          null,
          2
        );
        return;
      }

      const eventDate = "2026-12-31T12:00:00+00:00";
      const dwcRecords = [
        {
          "dwc:individualID": subjectId,
          "dwc:eventDate": eventDate,
          "dwc:measurementType": behavior,
          "dwc:measurementValue": intensity || "observed",
          "dwc:basisOfRecord": "HumanObservation",
        },
        {
          "dwc:individualID": subjectId,
          "dwc:eventDate": eventDate,
          "dwc:measurementType": "heart_rate_bpm",
          "dwc:measurementValue": String(hr),
          "dwc:basisOfRecord": "MachineObservation",
        },
        {
          "dwc:individualID": subjectId,
          "dwc:eventDate": eventDate,
          "dwc:measurementType": "resp_rate_bpm",
          "dwc:measurementValue": String(rr),
          "dwc:basisOfRecord": "MachineObservation",
        },
        {
          "dwc:individualID": subjectId,
          "dwc:eventDate": eventDate,
          "dwc:measurementType": "body_temp_c",
          "dwc:measurementValue": String(temp),
          "dwc:basisOfRecord": "MachineObservation",
        },
        {
          "dwc:individualID": subjectId,
          "dwc:eventDate": eventDate,
          "dwc:measurementType": "cortisol_nmolL",
          "dwc:measurementValue": String(cortisol),
          "dwc:basisOfRecord": "MachineObservation",
        },
      ];

      statusEl.className = "sandbox-status is-valid";
      statusEl.textContent =
        foundWords.length > 0
          ? `200 VALID // Parser stripped [${foundWords.join(", ")}] -> 5 DwC MeasurementOrFact rows ready for SQLite Star Schema`
          : "200 VALID // Strict Pydantic + PubMed bounds passed -> 5 DwC MeasurementOrFact rows ready for SQLite Star Schema";

      outputEl.textContent = JSON.stringify(
        {
          observation_id: obsId,
          de_biased_notes: cleanedNotes || null,
          stripped_terms: foundWords,
          star_schema_rows: {
            dim_subject: 1,
            dim_session: 1,
            dim_time: 1,
            fact_observation: 1,
            fact_dwc_measurement: dwcRecords.length,
          },
          dwc_measurement_or_fact: dwcRecords,
        },
        null,
        2
      );
    }

    root.querySelectorAll("[data-sb-preset]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const key = btn.getAttribute("data-sb-preset");
        const p = PRESETS[key];
        if (!p) return;
        Object.keys(p).forEach((k) => { fields[k].value = String(p[k]); });
        validateAndRender(key === "anthropomorphic");
      });
    });

    const validateBtn = document.getElementById("sb-validate-btn");
    const stripBtn = document.getElementById("sb-strip-btn");
    if (validateBtn) validateBtn.addEventListener("click", () => validateAndRender(false));
    if (stripBtn) stripBtn.addEventListener("click", () => validateAndRender(true));
    if (copyJsonBtn) {
      copyJsonBtn.addEventListener("click", () => {
        if (!navigator.clipboard) return;
        navigator.clipboard.writeText(outputEl.textContent || "").then(() => {
          const prev = copyJsonBtn.textContent;
          copyJsonBtn.textContent = "Copied!";
          window.setTimeout(() => { copyJsonBtn.textContent = prev; }, 1400);
        });
      });
    }

    validateAndRender(false);
  }

  function initDevToFeed() {
    const grid = document.getElementById("devto-feed");
    const status = document.getElementById("devto-status");
    if (!grid || !status) return;

    const FALLBACK = [
      {
        title: "Zero-Temperature Foundation Models for Field Ethology",
        url: "https://dev.to/sothiss",
        readable_publish_date: "DEV.to Archive",
        description: "Locking Gemini inference at T=0.0 with strict Pydantic v2 JSON schemas to eliminate anthropomorphic drift.",
        tag_list: ["python", "ethology", "pydantic", "gemini"],
      },
      {
        title: "The Solo Maintainer Charter: Pure Python & <= 8 Dependencies",
        url: "https://dev.to/sothiss",
        readable_publish_date: "DEV.to Archive",
        description: "Preventing dependency rot and polyglot sprawl in single-investigator open-science software.",
        tag_list: ["opensource", "python", "architecture"],
      },
    ];

    function renderCards(articles, sourceLabel) {
      grid.textContent = "";
      articles.forEach((art) => {
        const card = document.createElement("article");
        card.className = "feed-card";

        const top = document.createElement("div");
        const meta = document.createElement("div");
        meta.className = "badge-row";
        const dateBadge = document.createElement("span");
        dateBadge.className = "badge badge-amber";
        dateBadge.textContent = art.readable_publish_date || "DEV.to";
        meta.appendChild(dateBadge);
        (art.tag_list || []).slice(0, 3).forEach((tag) => {
          const t = document.createElement("span");
          t.className = "badge";
          t.textContent = `#${tag}`;
          meta.appendChild(t);
        });

        const h3 = document.createElement("h3");
        h3.className = "project-title";
        h3.style.marginTop = "0.75rem";
        h3.textContent = art.title;

        const desc = document.createElement("p");
        desc.className = "text-secondary";
        desc.style.fontSize = "13.5px";
        desc.style.margin = "0.5rem 0 0";
        desc.textContent = art.description || "";

        top.append(meta, h3, desc);

        const link = document.createElement("a");
        link.className = "font-mono text-amber";
        link.style.fontSize = "12px";
        link.href = art.url;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        link.textContent = "Read on DEV.to \u2197";

        card.append(top, link);
        grid.appendChild(card);
      });
      status.textContent = sourceLabel;
    }

    const controller = new AbortController();
    const timer = window.setTimeout(() => controller.abort(), 4000);
    fetch("https://dev.to/api/articles?username=sothiss&per_page=6", {
      signal: controller.signal,
    })
      .then((res) => (res.ok ? res.json() : Promise.reject(new Error(String(res.status)))))
      .then((data) => {
        window.clearTimeout(timer);
        if (Array.isArray(data) && data.length > 0) {
          renderCards(data, `Live DEV.to API (${data.length} articles)`);
        } else {
          renderCards(FALLBACK, "DEV.to Profile Ready (Static Archive Fallback)");
        }
      })
      .catch(() => {
        window.clearTimeout(timer);
        renderCards(FALLBACK, "Static Archive Fallback (DEV.to API unreachable)");
      });
  }

  document.addEventListener("DOMContentLoaded", () => {
    initMobileDrawer();
    initSocialStrip();
    initHeartbeat();
    initDiffInspector();
    initPipelineControls();
    initEthopipeSandbox();
    initDevToFeed();
  });
})();
