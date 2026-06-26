(function () {
    "use strict";

    const config     = window.QUIZ_CONFIG || {};
    const rawDataEl  = document.getElementById("raw-questions-data");
    const rawData    = rawDataEl ? JSON.parse(rawDataEl.textContent) : { questions: [] };
    const questions  = rawData.questions || [];
    const deadlineTs = config.deadlineTs || rawData.deadline_ts;

    const savedAnswersEl = document.getElementById("saved-answers-data");
    const savedAnswers   = savedAnswersEl ? JSON.parse(savedAnswersEl.textContent) : {};

    const els = {
        toolbar:           document.getElementById("quizToolbar"),
        rangeSelector:     document.getElementById("rangeSelector"),
        questionContainer: document.getElementById("question-container"),
        controls:          document.getElementById("controlsContainer"),
        nextBtn:           document.getElementById("nextBtn"),
        explanationBox:    document.getElementById("explanation-box"),
        resultContainer:   document.getElementById("result-container"),
    };

    const state = {
        mode:            "instant",
        order:           questions.map((_, i) => i),
        currentIndex:    0,
        answers:         savedAnswers,
        answered:        new Set(Object.keys(savedAnswers).map(Number)),
        awaitingAdvance: false,
        finished:        false,
    };

    init();


    function init() {
        if (!questions.length) {
            els.questionContainer.innerHTML = "<p>В этом тесте пока нет вопросов.</p>";
            els.controls.style.display = "none";
            return;
        }
        buildToolbar();
        startTimer();
        renderQuestion();
        els.nextBtn.addEventListener("click", onNextClick);
    }


    function buildToolbar() {
        els.toolbar.innerHTML = `
            <span id="progressLabel" style="font-size:13px; color:var(--text-muted);"></span>
            <span id="timerLabel" style="font-size:13px; font-weight:600;"></span>
        `;
        updateProgressLabel();
    }


    function startTimer() {
        if (!deadlineTs) return;
        let handle = null;
        const tick = () => {
            const remaining = deadlineTs - Math.floor(Date.now() / 1000);
            const label = document.getElementById("timerLabel");
            if (remaining <= 0) {
                if (label) label.textContent = "00:00";
                if (handle) clearInterval(handle);
                if (!state.finished) onTimeExpired();
                return;
            }
            const m = String(Math.floor(remaining / 60)).padStart(2, "0");
            const s = String(remaining % 60).padStart(2, "0");
            if (label) {
                label.textContent = `${m}:${s}`;
                label.style.color = remaining <= 300 ? "var(--danger)" : "";
            }
        };
        tick();
        handle = setInterval(tick, 1000);
    }

    function onTimeExpired() {
        window.alert("Время на выполнение теста истекло. Сохраняем то, что успели сделать...");
        finishTest();
    }


    function currentQuestion() {
        return questions[state.order[state.currentIndex]];
    }

    function updateProgressLabel() {
        const label = document.getElementById("progressLabel");
        if (label) label.textContent = `Вопрос ${state.currentIndex + 1} из ${state.order.length}`;
    }

    function renderQuestion() {
        const q = currentQuestion();
        updateProgressLabel();
        els.explanationBox.style.display = "none";
        els.nextBtn.disabled             = false;
        els.nextBtn.textContent = state.currentIndex === state.order.length - 1
            ? "Завершить тест"
            : "Ответить";

        let imagesHtml = "";
        if (q.images && q.images.length) {
            imagesHtml = `<div class="image-grid">${
                q.images.map(src => `<img src="${escapeAttr(src)}" alt="">`).join("")
            }</div>`;
        }

        let answerHtml = "";
        if (q.type === "single" || q.type === "multiple") {
            const inputType = q.type === "single" ? "radio" : "checkbox";
            answerHtml = q.options.map(opt => `
                <label class="answer-choice" data-option-id="${opt.id}">
                    <input type="${inputType}" name="answer" value="${opt.id}">
                    <span>${escapeHtml(opt.text)}</span>
                </label>
            `).join("");
        } else if (q.type === "matching") {
            answerHtml = q.left_items.map(item => `
                <div class="matching-row" data-left-pair-id="${item.pair_id}">
                    <div style="min-width:200px;">${escapeHtml(item.text)}</div>
                    <select class="matching-select">
                        <option value="" disabled selected>Выберите соответствие</option>
                        ${q.right_items.map(r => `<option value="${escapeAttr(r)}">${escapeHtml(r)}</option>`).join("")}
                    </select>
                </div>
            `).join("");
        }

        const answeredBadge = state.answered.has(q.id)
            ? `<span class="badge badge-blue" style="margin-left:8px; font-size:11px;">Отвечен</span>`
            : "";

        els.questionContainer.innerHTML = `
            <span class="badge badge-primary">Вопрос ${state.currentIndex + 1}</span>
            ${answeredBadge}
            <h2 style="margin-bottom:14px; margin-top:8px;">${escapeHtml(q.text)}</h2>
            ${imagesHtml}
            <div id="answerArea">${answerHtml}</div>
        `;

        restoreSavedSelection(q);

        if (state.answered.has(q.id)) {
            showFeedback(q, state.answers[q.id]);
            state.awaitingAdvance = true;
            els.nextBtn.textContent = state.currentIndex === state.order.length - 1
                ? "Завершить тест"
                : "Дальше";
        }
    }

    function restoreSavedSelection(q) {
        const saved = state.answers[q.id];
        if (!saved) return;
        if (q.type === "single" || q.type === "multiple") {
            (saved.option_ids || []).forEach(id => {
                const input = document.querySelector(`#answerArea input[value="${id}"]`);
                if (input) input.checked = true;
            });
        } else if (q.type === "matching") {
            (saved.pairs || []).forEach(p => {
                const row = document.querySelector(`.matching-row[data-left-pair-id="${p.left_pair_id}"]`);
                if (row) row.querySelector("select").value = p.right_side;
            });
        }
    }


    function collectAnswer(q) {
        if (q.type === "single") {
            const input = document.querySelector('#answerArea input[name="answer"]:checked');
            return input
                ? { question_id: q.id, type: "single", option_ids: [parseInt(input.value, 10)] }
                : null;
        }
        if (q.type === "multiple") {
            const inputs = document.querySelectorAll('#answerArea input[name="answer"]:checked');
            return inputs.length
                ? { question_id: q.id, type: "multiple", option_ids: Array.from(inputs).map(i => parseInt(i.value, 10)) }
                : null;
        }
        if (q.type === "matching") {
            const rows  = document.querySelectorAll("#answerArea .matching-row");
            const pairs = [];
            for (const row of rows) {
                const select = row.querySelector("select");
                if (!select.value) return null;
                pairs.push({ left_pair_id: parseInt(row.dataset.leftPairId, 10), right_side: select.value });
            }
            return { question_id: q.id, type: "matching", pairs };
        }
        return null;
    }


    function onNextClick() {
        const q = currentQuestion();

        if (state.awaitingAdvance) {
            state.awaitingAdvance = false;
            advance();
            return;
        }

        const answer = collectAnswer(q);
        if (!answer) {
            window.alert("Выберите вариант ответа перед тем как продолжить.");
            return;
        }
        state.answers[q.id] = answer;

        els.nextBtn.disabled = true;
        sendSingleAnswer(answer)
            .then((info) => {
                state.answered.add(q.id);
                showFeedback(q, answer, info);
                state.awaitingAdvance = true;
                els.nextBtn.disabled  = false;
                els.nextBtn.textContent = state.currentIndex === state.order.length - 1
                    ? "Завершить тест"
                    : "Дальше";
                if (!info.is_correct) els.nextBtn.style.display = "inline-flex";
            })
            .catch((err) => {
                if (err === "test_finished") return;
                window.showModal(
                    "Ошибка сохранения теста",
                    "Не удалось сохранить ответ. Проверьте соединение и попробуйте снова.",
                    "Попробовать снова",
                    () => sendSingleAnswer(answer)
                );
                els.nextBtn.disabled = false;
            });
    }

    function advance() {
        if (state.currentIndex < state.order.length - 1) {
            state.currentIndex += 1;
            renderQuestion();
        } else {
            finishTest();
        }
    }


    function showFeedback(q, answer, info = null) {
        if (q.type === "single" || q.type === "multiple") {
            const chosenSet  = new Set(answer.option_ids || []);
            document.querySelectorAll("#answerArea .answer-choice").forEach((choice) => {
                const id = parseInt(choice.dataset.optionId, 10);
                choice.classList.add("disabled");
                choice.querySelector("input").disabled = true;

                if (chosenSet.has(id)) {
                    choice.classList.add("selected-answer");
                }
            });
        } else if (q.type === "matching") {
            document.querySelectorAll("#answerArea .matching-row").forEach((row) => {
                const select = row.querySelector("select");
                select.disabled = true;
                row.classList.add("selected-answer");
            });
        }
    }


    function finishTest() {
        if (state.finished) return;
        state.finished          = true;
        els.nextBtn.disabled    = true;
        els.nextBtn.textContent = "Завершение...";

        fetch(config.finishTestUrl, {
            method:      "POST",
            credentials: "same-origin",
            headers:     { "X-CSRFToken": getCsrfToken() },
        })
            .then((res) => res.json())
            .then((result) => {
                if (result.result_url) {
                    window.location.href = result.result_url;
                } else {
                    renderResultInline(result);
                }
            })
            .catch(() => {
                window.alert("Не удалось завершить тест. Попробуйте ещё раз.");
                state.finished          = false;
                els.nextBtn.disabled    = false;
                els.nextBtn.textContent = "Завершить тест";
            });
    }

    function renderResultInline(result) {
        els.questionContainer.style.display = "none";
        els.controls.style.display          = "none";
        els.explanationBox.style.display    = "none";
        els.toolbar.style.display           = "none";

        els.resultContainer.style.display = "block";
        els.resultContainer.innerHTML = `
            <h2>Тест завершён</h2>
            <div class="stats-grid">
                <div class="stat-item">
                    <span>Правильно</span>
                    <span class="stat-value">${result.correct}</span>
                </div>
                <div class="stat-item">
                    <span>Всего вопросов</span>
                    <span class="stat-value">${result.total}</span>
                </div>
                <div class="stat-item">
                    <span>Процент</span>
                    <span class="stat-value">${result.percentage}%</span>
                </div>
            </div>
            <div class="btn-container" style="justify-content:center;">
                <a class="btn btn-primary" href="${config.homeUrl}">К списку тестов</a>
            </div>
        `;
    }


    function sendSingleAnswer(answer) {
        return fetch(config.submitAnswerUrl, {
            method:      "POST",
            credentials: "same-origin",
            headers:     { "Content-Type": "application/json", "X-CSRFToken": getCsrfToken() },
            body:        JSON.stringify(answer),
        }).then((res) => {
            if (res.status === 409) {
                window.showModal(
                    "Тест завершен",
                    "Тест принудительно завершен. Пройти дальше не получится",
                    "Обновить страницу",
                    () => window.location.reload()
                );
                return Promise.reject("test_finished");
            }
            if (!res.ok) throw new Error("submit failed: " + res.status);
            return res.json();
        });
    }

    function getCsrfToken() {
        const input = document.querySelector('input[name="csrfmiddlewaretoken"]');
        return input ? input.value : "";
    }

    function escapeHtml(str) {
        const div = document.createElement("div");
        div.textContent = str == null ? "" : String(str);
        return div.innerHTML;
    }

    function escapeAttr(str) {
        return escapeHtml(str).replace(/"/g, "&quot;");
    }
})();