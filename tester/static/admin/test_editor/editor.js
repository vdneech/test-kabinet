const state = {
    test_id: null,
    discipline_id: null,
    discipline_name: '',
    questions: []
};

let importParsed = null;
let importRaw = null;

function esc(str) {
    return String(str ?? '')
        .replace(/&/g, '&amp;').replace(/"/g, '&quot;')
        .replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

function showError(msg) {
    const el = document.getElementById('te-error');
    const span = document.getElementById('te-error-text');
    if (span) span.textContent = msg; else el.textContent = msg;
    el.style.display = msg ? 'flex' : 'none';
    if (msg) el.scrollIntoView({behavior: 'smooth', block: 'center'});
}

function setStatus(msg) {
    document.getElementById('te-status').textContent = msg;
}

function anchorId(qIdx) {
    return `q-${qIdx}`;
}

function restoreAnchor() {
    const hash = window.location.hash;
    if (!hash) return;
    const el = document.querySelector(hash);
    if (el) setTimeout(() => el.scrollIntoView({behavior: 'smooth', block: 'start'}), 60);
}

function render() {
    const container = document.getElementById('te-questions');
    container.innerHTML = '';

    let visibleIdx = 0;
    state.questions.forEach((q, qIdx) => {
        if (q._deleted) return;
        visibleIdx++;

        const div = document.createElement('div');
        div.className = 'te-question';
        div.id = anchorId(qIdx);
        div.innerHTML = buildQuestionHTML(q, qIdx, visibleIdx);
        container.appendChild(div);
    });
}

function buildQuestionHTML(q, qIdx, num) {
    const typeOptions = [
        ['single', 'Одиночный выбор'],
        ['multiple', 'Множественный выбор'],
        ['matching', 'Установление соответствия'],
    ].map(([v, l]) => `<option value="${v}" ${q.type === v ? 'selected' : ''}>${l}</option>`).join('');

    return `
        <div class="te-question-header">
            <span>
                Вопрос №${num}
            </span>
            <button type="button" class="btn-del" onclick="deleteQuestion(${qIdx})">
                <i data-lucide="trash-2" style="width:13px;height:13px;"></i> Удалить
            </button>
        </div>

        <div class="te-fg">
            <label>Текст вопроса</label>
            <textarea oninput="state.questions[${qIdx}].text = this.value">${esc(q.text)}</textarea>
        </div>

        <div class="te-fg">
            <label>Тип вопроса</label>
            <select onchange="changeType(${qIdx}, this.value)">${typeOptions}</select>
        </div>

        <div class="te-nested">
            <h4>${q.type === 'matching' ? 'Пары соответствий' : 'Варианты ответов'}</h4>
            <div id="rows-${qIdx}">${buildRows(q, qIdx)}</div>
            <button type="button" class="btn-add-row" onclick="addRow(${qIdx})">
                <i data-lucide="plus" style="width:12px;height:12px;"></i>
                ${q.type === 'matching' ? 'Добавить пару' : 'Добавить вариант'}
            </button>
        </div>

        <div class="te-images">
            <h4>
                Изображения
                <span style="font-weight:normal;text-transform:none;font-size:11px;"> — не более 3</span>
            </h4>
            <div class="te-img-list" id="imgs-${qIdx}">${buildImages(q, qIdx)}</div>
            ${buildImagesFooter(q, qIdx)}
        </div>
    `;
}

function buildRows(q, qIdx) {
    let html = '';
    if (q.type === 'matching') {
        (q.matching_pairs || []).forEach((p, pIdx) => {
            if (p._deleted) return;
            html += `
                <div class="te-row">
                    <input type="text" placeholder="Левая часть" value="${esc(p.left_side)}"
                           oninput="state.questions[${qIdx}].matching_pairs[${pIdx}].left_side = this.value">
                    <span class="sep">—</span>
                    <input type="text" placeholder="Правая часть" value="${esc(p.right_side)}"
                           oninput="state.questions[${qIdx}].matching_pairs[${pIdx}].right_side = this.value">
                    <button type="button" class="btn-del" onclick="deleteRow(${qIdx}, ${pIdx})">
                        <i data-lucide="x" style="width:13px;height:13px;"></i>
                    </button>
                </div>`;
        });
    } else {
        const inputType = q.type === 'single' ? 'radio' : 'checkbox';
        const inputTitle = q.type === 'single' ? 'Правильный ответ' : 'Правильный ответ (можно несколько)';
        (q.answer_options || []).forEach((o, oIdx) => {
            if (o._deleted) return;
            html += `
                <div class="te-row">
                    <input type="${inputType}" name="correct-${qIdx}" title="${inputTitle}"
                           ${o.is_correct ? 'checked' : ''}
                           onchange="updateCorrect(${qIdx}, ${oIdx}, this)">
                    <input type="text" placeholder="Текст варианта" value="${esc(o.text)}"
                           oninput="state.questions[${qIdx}].answer_options[${oIdx}].text = this.value">
                    <button type="button" class="btn-del" onclick="deleteRow(${qIdx}, ${oIdx})">
                        <i data-lucide="x" style="width:13px;height:13px;"></i>
                    </button>
                </div>`;
        });
    }
    return html;
}

function buildImages(q, qIdx) {
    let html = '';
    (q.images || []).forEach((img, imgIdx) => {
        if (img._deleted) return;
        const src = img.url ? img.url : URL.createObjectURL(img.file);
        html += `
            <div class="te-img-item">
                <img src="${src}" alt="">
                <button type="button" class="te-img-del" title="Удалить изображение"
                        onclick="deleteImage(${qIdx}, ${imgIdx})">
                    <i data-lucide="x" style="width:12px;height:12px;"></i>
                </button>
            </div>`;
    });
    return html || '<span class="te-img-empty">Изображений нет</span>';
}

function buildImagesFooter(q, qIdx) {
    const count = (q.images || []).filter(i => !i._deleted).length;
    if (count >= 3) return '<p class="te-img-limit">Достигнут лимит в 3 изображения</p>';
    return `<input type="file" accept="image/*" multiple style="margin-top:6px;font-size:12px;"
                   onchange="uploadImages(event, ${qIdx})">`;
}

function reloadIcons() {
    if (window.lucide) lucide.createIcons();
}

function addQuestion() {
    state.questions.push({text: '', type: 'single', answer_options: [], matching_pairs: [], images: []});
    render();
    reloadIcons();
    const cards = document.querySelectorAll('.te-question');
    const last = cards[cards.length - 1];
    if (last) {
        last.scrollIntoView({behavior: 'smooth', block: 'start'});
        history.replaceState(null, '', `#${last.id}`);
    }
}

function deleteQuestion(qIdx) {
    if (!confirm('Удалить вопрос?')) return;
    if (state.questions[qIdx].id) {
        state.questions[qIdx]._deleted = true;
    } else {
        state.questions.splice(qIdx, 1);
    }
    if (window.location.hash === `#${anchorId(qIdx)}`) {
        history.replaceState(null, '', window.location.pathname);
    }
    render();
    reloadIcons();
}

function changeType(qIdx, newType) {
    const q = state.questions[qIdx];
    const oldType = q.type;
    q.type = newType;

    if (newType === 'matching' && oldType !== 'matching') {
        q.answer_options.forEach(o => {
            if (!o.id) o._hide = true; else o._deleted = true;
        });
        q.answer_options = q.answer_options.filter(o => !o._hide);
        if (!q.matching_pairs) q.matching_pairs = [];
    }
    if (newType !== 'matching' && oldType === 'matching') {
        q.matching_pairs.forEach(p => {
            if (!p.id) p._hide = true; else p._deleted = true;
        });
        q.matching_pairs = q.matching_pairs.filter(p => !p._hide);
        if (!q.answer_options) q.answer_options = [];
    }
    render();
    reloadIcons();
}

function addRow(qIdx) {
    const q = state.questions[qIdx];
    if (q.type === 'matching') {
        q.matching_pairs.push({left_side: '', right_side: ''});
    } else {
        q.answer_options.push({text: '', is_correct: false});
    }
    render();
    reloadIcons();
}

function deleteRow(qIdx, idx) {
    const q = state.questions[qIdx];
    const arr = q.type === 'matching' ? q.matching_pairs : q.answer_options;
    if (arr[idx].id) {
        arr[idx]._deleted = true;
    } else {
        arr.splice(idx, 1);
    }
    render();
    reloadIcons();
}

function updateCorrect(qIdx, oIdx, el) {
    const q = state.questions[qIdx];
    if (q.type === 'single') {
        q.answer_options.forEach((o, i) => o.is_correct = i === oIdx);
    } else {
        q.answer_options[oIdx].is_correct = el.checked;
    }
}

function uploadImages(event, qIdx) {
    const q = state.questions[qIdx];
    for (const file of Array.from(event.target.files)) {
        const count = q.images.filter(i => !i._deleted).length;
        if (count >= 3) {
            alert('Нельзя добавить более 3 изображений к вопросу');
            break;
        }
        q.images.push({file});
    }
    render();
    reloadIcons();
}

function deleteImage(qIdx, imgIdx) {
    const img = state.questions[qIdx].images[imgIdx];
    if (img.id) {
        img._deleted = true;
    } else {
        state.questions[qIdx].images.splice(imgIdx, 1);
    }
    render();
    reloadIcons();
}

function validate() {
    if (!state.discipline_name.trim()) return 'Название дисциплины не может быть пустым.';
    const active = state.questions.filter(q => !q._deleted);
    if (!active.length) return 'Добавьте хотя бы один вопрос.';

    for (let i = 0; i < state.questions.length; i++) {
        const q = state.questions[i];
        if (q._deleted) continue;
        const n = state.questions.slice(0, i + 1).filter(x => !x._deleted).length;

        if (!q.text.trim()) return `Вопрос №${n}: заполните текст вопроса.`;

        if (q.type === 'matching') {
            const pairs = (q.matching_pairs || []).filter(p => !p._deleted);
            if (!pairs.length) return `Вопрос №${n}: добавьте хотя бы одну пару соответствий.`;
            for (const p of pairs) {
                if (!p.left_side.trim() || !p.right_side.trim())
                    return `Вопрос №${n}: заполните обе стороны каждой пары.`;
            }
        } else {
            const opts = (q.answer_options || []).filter(o => !o._deleted);
            if (opts.length < 2) return `Вопрос №${n}: нужно минимум 2 варианта ответа.`;
            if (!opts.some(o => o.is_correct)) return `Вопрос №${n}: отметьте правильный ответ.`;
            if (!opts.every(o => o.text.trim())) return `Вопрос №${n}: заполните текст всех вариантов.`;
        }
    }
    return null;
}

function saveAll() {
    showError('');
    const err = validate();
    if (err) {
        showError(err);
        return;
    }

    const form = document.getElementById('te-form');
    form.classList.add('te-saving');
    setStatus('Сохранение…');

    const formData = new FormData();
    const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]').value;

    const groupSelect = document.getElementById('groups');
    const groupsToSend = groupSelect ? Array.from(groupSelect.selectedOptions).map(opt => opt.value) : [];


    const meta = {
        test_id: state.test_id,
        discipline_id: state.discipline_id,
        discipline_name: state.discipline_name,
        groups: groupsToSend,
        questions: state.questions.map((q, qIdx) => ({
            id: q.id,
            client_index: qIdx,
            text: q.text,
            type: q.type,
            _deleted: q._deleted || false,
            answer_options: (q.answer_options || []).map(o => ({
                id: o.id, text: o.text, is_correct: o.is_correct, _deleted: o._deleted || false
            })),
            matching_pairs: (q.matching_pairs || []).map(p => ({
                id: p.id, left_side: p.left_side, right_side: p.right_side, _deleted: p._deleted || false
            })),
            images: (q.images || []).map(img => ({id: img.id || null, _deleted: img._deleted || false}))
        }))
    };



    formData.append('meta_data', JSON.stringify(meta));

    state.questions.forEach((q, qIdx) => {
        if (q._deleted) return;
        (q.images || []).forEach(img => {
            if (img.file) formData.append(`images_q_${qIdx}`, img.file);
        });
    });

    fetch(window.location.href, {
        method: 'POST',
        headers: {'X-CSRFToken': csrfToken},
        body: formData
    })
        .then(res => {
            if (res.ok) {
                setStatus('Сохранено ✓');
                setTimeout(() => {
                    window.location.href = '../';
                }, 600);
            } else {
                return res.json().then(d => {
                    throw new Error(d.error || 'Неизвестная ошибка');
                });
            }
        })
        .catch(e => {
            showError(e.message);
            setStatus('');
        })
        .finally(() => {
            form.classList.remove('te-saving');
        });
}

function openImportModal() {
    document.getElementById('te-import-modal').classList.add('open');
    resetImportModal();
}

function closeImportModal() {
    document.getElementById('te-import-modal').classList.remove('open');
}

function handleModalOverlayClick(e) {
    if (e.target === document.getElementById('te-import-modal')) closeImportModal();
}

function resetImportModal() {
    importParsed = null;
    importRaw = null;
    document.getElementById('import-file-input').value = '';
    document.getElementById('import-filename').textContent = '';
    document.getElementById('te-preview').style.display = 'none';
    document.getElementById('te-import-opts').style.display = 'none';
    document.getElementById('btn-do-import').disabled = true;
    document.getElementById('te-import-err').textContent = '';
    document.getElementById('te-preview-list').innerHTML = '';
    document.getElementById('te-preview-stats').textContent = '';
    document.getElementById('te-dropzone').classList.remove('drag-over');
}

function handleDragOver(e) {
    e.preventDefault();
    document.getElementById('te-dropzone').classList.add('drag-over');
}

function handleDragLeave() {
    document.getElementById('te-dropzone').classList.remove('drag-over');
}

function handleDrop(e) {
    e.preventDefault();
    document.getElementById('te-dropzone').classList.remove('drag-over');
    const file = e.dataTransfer.files[0];
    if (file) processImportFile(file);
}

function handleFileSelect(e) {
    const file = e.target.files[0];
    if (file) processImportFile(file);
}

function processImportFile(file) {
    const errEl = document.getElementById('te-import-err');
    errEl.textContent = '';

    if (!file.name.endsWith('.json') && file.type !== 'application/json') {
        errEl.textContent = 'Файл должен быть в формате .json';
        return;
    }

    document.getElementById('import-filename').textContent = file.name;

    const reader = new FileReader();
    reader.onload = (e) => {
        try {
            importRaw = JSON.parse(e.target.result);
            const result = adaptImportJSON(importRaw);
            importParsed = result.questions;
            renderImportPreview(result);
        } catch (err) {
            errEl.textContent = 'Ошибка разбора JSON: ' + err.message;
            importParsed = null;
            document.getElementById('btn-do-import').disabled = true;
        }
    };
    reader.readAsText(file, 'utf-8');
}

function adaptImportJSON(raw) {
    if (!raw || typeof raw !== 'object') throw new Error('Корень JSON должен быть объектом');
    const rawQuestions = raw.questions;
    if (!Array.isArray(rawQuestions) || !rawQuestions.length)
        throw new Error('Поле "questions" отсутствует или пустое');

    const questions = [], warnings = [], skipped = [];

    rawQuestions.forEach((rq, idx) => {
        const num = rq.number ?? (idx + 1);
        const text = (rq.text || '').trim();

        if (!text) {
            skipped.push({num, text: '(пустой текст)', reason: 'Текст вопроса отсутствует'});
            return;
        }

        if (rq.type && (rq.answer_options || rq.matching_pairs)) {
            const type = rq.type;
            if (type === 'matching') {
                const pairs = (rq.matching_pairs || []).filter(p => p.left_side && p.right_side);
                if (!pairs.length) {
                    skipped.push({num, text, reason: 'matching без пар'});
                    return;
                }
                questions.push({
                    text, type: 'matching', answer_options: [],
                    matching_pairs: pairs.map(p => ({left_side: p.left_side.trim(), right_side: p.right_side.trim()})),
                    images: []
                });
                return;
            }
            const opts = (rq.answer_options || []).filter(o => o.text);
            if (opts.length < 2) {
                skipped.push({num, text, reason: 'меньше 2 вариантов ответа'});
                return;
            }
            if (!opts.some(o => o.is_correct)) {
                warnings.push({
                    num,
                    text,
                    note: 'ни один вариант не отмечен правильным — первый помечен автоматически'
                });
                opts[0].is_correct = true;
            }
            questions.push({
                text, type,
                answer_options: opts.map(o => ({text: o.text.trim(), is_correct: !!o.is_correct})),
                matching_pairs: [], images: []
            });
            return;
        }

        if (rq.options && Array.isArray(rq.options.answers)) {
            const answers = rq.options.answers.map(a => String(a).trim()).filter(Boolean);
            if (answers.length < 2) {
                skipped.push({num, text, reason: 'меньше 2 вариантов ответа'});
                return;
            }

            const correctRaw = rq.options.correct;
            const type = Array.isArray(correctRaw) ? 'multiple' : 'single';
            const correctSet = new Set(
                Array.isArray(correctRaw)
                    ? correctRaw.map(c => String(c).trim())
                    : [String(correctRaw ?? '').trim()]
            );

            let matchedAny = false;
            const answer_options = answers.map(a => {
                const is_correct = correctSet.has(a);
                if (is_correct) matchedAny = true;
                return {text: a, is_correct};
            });

            if (!matchedAny) {
                warnings.push({
                    num,
                    text,
                    note: `правильный ответ "${[...correctSet].join(', ')}" не найден — первый помечен автоматически`
                });
                answer_options[0].is_correct = true;
            }

            questions.push({text, type, answer_options, matching_pairs: [], images: []});
            return;
        }

        skipped.push({num, text, reason: 'неизвестная структура вопроса'});
    });

    if (!questions.length) throw new Error('Ни один вопрос не удалось распознать. Проверьте формат файла.');
    return {questions, warnings, skipped, title: raw.title || ''};
}

function renderImportPreview(result) {
    const {questions, warnings, skipped, title} = result;
    const warnNums = new Set(warnings.map(w => w.num));
    const skipNums = new Set(skipped.map(s => s.num));

    const totalSource = (importRaw.questions || []).length;
    document.getElementById('te-preview-stats').textContent =
        `${questions.length} из ${totalSource} вопросов` +
        (skipped.length ? ` · ${skipped.length} пропущено` : '') +
        (warnings.length ? ` · ${warnings.length} с предупреждением` : '');

    const listEl = document.getElementById('te-preview-list');
    listEl.innerHTML = '';

    (importRaw.questions || []).forEach((rq, idx) => {
        const num = rq.number ?? (idx + 1);
        const text = (rq.text || '(пустой текст)').trim();
        const isSkip = skipNums.has(num);
        const isWarn = warnNums.has(num);

        const div = document.createElement('div');
        div.className = 'te-preview-item' + (isSkip ? ' skip' : isWarn ? ' warn' : '');

        let badge = '';
        if (isSkip) {
            const reason = skipped.find(s => s.num === num)?.reason || '';
            badge = `<span class="pi-badge skip" title="${esc(reason)}">пропущен</span>`;
        } else if (isWarn) {
            const note = warnings.find(w => w.num === num)?.note || '';
            badge = `<span class="pi-badge warn" title="${esc(note)}">⚠ авто</span>`;
        } else {
            badge = `<span class="pi-badge new">✓</span>`;
        }

        const shortText = text.length > 80 ? text.slice(0, 80) + '…' : text;
        div.innerHTML = `<span class="pi-num">#${num}</span>${esc(shortText)}${badge}`;
        listEl.appendChild(div);
    });

    if (skipped.length) {
        const note = document.createElement('div');
        note.className = 'te-preview-item';
        note.style.cssText = 'color:var(--te-text-faint);font-style:italic;text-align:center;';
        note.textContent = `${skipped.length} вопрос(ов) пропущено — наведите курсор на метку для причины`;
        listEl.appendChild(note);
    }

    document.getElementById('te-preview').style.display = 'block';
    document.getElementById('te-import-opts').style.display = 'block';
    document.getElementById('btn-do-import').disabled = false;
    document.getElementById('te-import-err').textContent = '';

    if (title) {
        document.getElementById('import-use-title').closest('label').innerHTML =
            `<input type="checkbox" id="import-use-title" checked> Обновить название дисциплины: <strong>${esc(title)}</strong>`;
    }
}

function doImport() {
    if (!importParsed || !importParsed.length) return;

    const mode = document.querySelector('input[name="import-mode"]:checked').value;
    const useTitle = document.getElementById('import-use-title').checked;

    if (useTitle && importRaw.title) {
        state.discipline_name = importRaw.title.trim();
        const inp = document.getElementById('id_discipline_name');
        if (inp) inp.value = state.discipline_name;
    }

    if (mode === 'replace') {
        state.questions = state.questions.map(q => q.id ? {...q, _deleted: true} : null).filter(Boolean);
    }

    importParsed.forEach(q => state.questions.push({...q}));

    closeImportModal();
    render();
    reloadIcons();

    setTimeout(() => {
        const cards = document.querySelectorAll('.te-question');
        const first = cards[cards.length - importParsed.length];
        if (first) {
            first.scrollIntoView({behavior: 'smooth', block: 'start'});
            history.replaceState(null, '', `#${first.id}`);
        }
    }, 80);
}

document.addEventListener('DOMContentLoaded', () => {
    render();
    reloadIcons();
    restoreAnchor();
});