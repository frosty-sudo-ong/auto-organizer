
const input = document.getElementById('files');
const list = document.getElementById('fileList');
const btn = document.getElementById('organize');
const status = document.getElementById('status');

const duplicateBtn = document.getElementById('findDuplicates');
const duplicateResults = document.getElementById('duplicateResults');

input.addEventListener('change', showFiles);

function showFiles() {
    const fs = [...input.files];

    list.textContent = fs.length
        ? fs.map(f => `• ${f.name}`).join('　')
        : 'لم تختر أي ملفات بعد';

    btn.disabled = !fs.length;
    duplicateBtn.disabled = !fs.length;

    status.textContent = '';
    duplicateResults.replaceChildren();
}

document.getElementById('drop').addEventListener('dragover', e => {
    e.preventDefault();
});

document.getElementById('drop').addEventListener('drop', e => {
    e.preventDefault();
    input.files = e.dataTransfer.files;
    showFiles();
});

btn.addEventListener('click', async () => {
    if (!input.files.length) return;

    btn.disabled = true;
    status.textContent = 'جارٍ ترتيب الملفات...';

    try {
        const data = new FormData();

        [...input.files].forEach(f => data.append('files', f));

        const res = await fetch('/api/organize', {
            method: 'POST',
            body: data
        });

        if (!res.ok) throw new Error(await res.text());

        const blob = await res.blob();
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');

        a.href = url;
        a.download = 'organized-files.zip';
        a.click();

        URL.revokeObjectURL(url);
        status.textContent = 'تم تجهيز ملفك المرتب!';

    } catch (e) {
        status.textContent = 'تعذر الترتيب: ' + e.message;
    } finally {
        btn.disabled = !input.files.length;
    }
});

function formatBytes(bytes) {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(2) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(2) + ' MB';
}

duplicateBtn.addEventListener('click', async () => {
    if (!input.files.length) return;

    duplicateBtn.disabled = true;
    duplicateResults.textContent = 'جارٍ فحص الملفات...';

    try {
        const data = new FormData();

        [...input.files].forEach(f => data.append('files', f));

        const res = await fetch('/api/duplicates', {
            method: 'POST',
            body: data
        });

        if (!res.ok) throw new Error(await res.text());

        const result = await res.json();

        duplicateResults.replaceChildren();

        const summary = document.createElement('h3');
        summary.textContent = `عدد النسخ الزائدة: ${result.duplicate_count}`;

        const space = document.createElement('p');
        space.textContent = `المساحة الممكن توفيرها: ${formatBytes(result.saved_bytes)}`;

        duplicateResults.append(summary, space);

        if (!result.groups.length) {
            const message = document.createElement('p');
            message.textContent = 'لم يتم العثور على ملفات مكررة.';
            duplicateResults.append(message);
            return;
        }

        result.groups.forEach(group => {
            const card = document.createElement('div');
            card.className = 'duplicate-group';

            const heading = document.createElement('h4');
            heading.textContent = `مجموعة مكررة (${group.count} ملفات)`;

            card.append(heading);

            group.files.forEach(file => {
                const item = document.createElement('p');
                item.textContent = `${file.name} — ${formatBytes(file.size)}`;
                card.append(item);
            });

            duplicateResults.append(card);
        });

        const note = document.createElement('p');
        note.textContent =
            'راجع الملفات بنفسك قبل حذف النسخ الزائدة من جهازك. الفحص لا يحذف أي ملف.';
        duplicateResults.append(note);

    } catch (e) {
        duplicateResults.textContent = 'تعذر الفحص: ' + e.message;
    } finally {
        duplicateBtn.disabled = !input.files.length;
    }
});
