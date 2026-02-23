import { postJson, pretty, setText } from "/ui/ui-shared.js";

const urlForm = document.getElementById("url-form");
const pathForm = document.getElementById("path-form");
const urlInput = document.getElementById("url-input");
const fileInput = document.getElementById("file-input");
const folderInput = document.getElementById("folder-input");
const extInput = document.getElementById("ext-input");
const recursiveInput = document.getElementById("recursive-input");
const urlResult = document.getElementById("url-result");
const pathResult = document.getElementById("path-result");

const dropzone = document.getElementById("dropzone");
const uploadInput = document.getElementById("upload-input");
const folderUploadInput = document.getElementById("folder-upload-input");
const uploadSubmit = document.getElementById("upload-submit");
const uploadClear = document.getElementById("upload-clear");
const uploadCount = document.getElementById("upload-count");
const uploadList = document.getElementById("upload-list");
const uploadResult = document.getElementById("upload-result");
const uploadOverallBar = document.getElementById("upload-overall-bar");
const uploadOverallText = document.getElementById("upload-overall-text");

const pendingUploads = new Map();

const parseLines = (text) =>
  String(text || "")
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean);

const parseExtensions = (text) =>
  String(text || "")
    .split(",")
    .map((ext) => ext.trim())
    .filter(Boolean);

const summarizeBatch = (data) => ({
  total: data.total,
  processed: data.processed,
  succeeded: data.succeeded,
  failed: data.failed,
  failed_items: (data.items || [])
    .filter((item) => item.status !== "ingested")
    .map((item) => ({ input: item.input_value, status: item.status, error: item.error })),
  ingested_items: (data.items || [])
    .filter((item) => item.status === "ingested")
    .map((item) => ({ input: item.input_value, note_id: item.note_id, file_path: item.file_path })),
});

const fileKey = (file) => `${file.name}::${file.size}::${file.lastModified}`;

const formatBytes = (bytes) => {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
};

const updateOverallProgress = (percent) => {
  const clamped = Math.max(0, Math.min(100, percent));
  if (uploadOverallBar) uploadOverallBar.style.width = `${clamped.toFixed(1)}%`;
  if (uploadOverallText) uploadOverallText.textContent = `${clamped.toFixed(1)}%`;
};

const setUploadingState = (isUploading) => {
  if (uploadSubmit) uploadSubmit.disabled = isUploading;
  if (uploadClear) uploadClear.disabled = isUploading;
  if (uploadInput) uploadInput.disabled = isUploading;
  if (folderUploadInput) folderUploadInput.disabled = isUploading;
};

const renderUploadList = () => {
  if (!uploadList || !uploadCount) return;
  const items = Array.from(pendingUploads.values());
  uploadCount.textContent = `目前 ${items.length} 個檔案`;

  if (!items.length) {
    uploadList.innerHTML = "";
    return;
  }

  uploadList.innerHTML = items
    .slice(0, 200)
    .map((entry) => {
      const pct = Math.max(0, Math.min(100, entry.progress || 0));
      const status = entry.status || "pending";
      const statusLabel =
        status === "success"
          ? "完成"
          : status === "failed"
            ? `失敗: ${entry.error || "unknown"}`
            : status === "uploading"
              ? "上傳中"
              : "待上傳";
      return `
        <li>
          <div class="file-row">
            <span>${entry.file.name}</span>
            <small>${formatBytes(entry.file.size)} | ${statusLabel}</small>
          </div>
          <div class="file-progress-track">
            <div class="file-progress-bar" style="width:${pct.toFixed(1)}%"></div>
          </div>
        </li>
      `;
    })
    .join("");
};

const addFiles = (files) => {
  for (const file of files || []) {
    if (!(file instanceof File)) continue;
    const key = fileKey(file);
    if (!pendingUploads.has(key)) {
      pendingUploads.set(key, {
        file,
        progress: 0,
        status: "pending",
        error: null,
      });
    }
  }
  renderUploadList();
};

const uploadBatchFiles = (files, onProgress) =>
  new Promise((resolve, reject) => {
    const formData = new FormData();
    for (const file of files) {
      formData.append("files", file, file.name);
    }

    const xhr = new XMLHttpRequest();
    xhr.open("POST", "/api/v1/notes/upload/batch");

    xhr.upload.onprogress = (event) => {
      if (!event.lengthComputable) return;
      const percent = (event.loaded / event.total) * 100;
      onProgress(percent);
    };

    xhr.onerror = () => reject(new Error("Network error"));
    xhr.onabort = () => reject(new Error("Upload aborted"));

    xhr.onload = () => {
      let parsed;
      try {
        parsed = xhr.responseText ? JSON.parse(xhr.responseText) : {};
      } catch {
        reject(new Error(`Invalid response: HTTP ${xhr.status}`));
        return;
      }

      if (xhr.status < 200 || xhr.status >= 300) {
        reject(new Error(parsed.detail || `Upload failed: HTTP ${xhr.status}`));
        return;
      }

      resolve(parsed);
    };

    xhr.send(formData);
  });

const uploadPendingFiles = async () => {
  const entries = Array.from(pendingUploads.values());
  if (!entries.length) {
    setText(uploadResult, "請先拖曳或選擇至少一個檔案");
    return;
  }

  const files = entries.map((entry) => entry.file);
  const totalBytes = files.reduce((sum, file) => sum + file.size, 0);
  const confirmed = window.confirm(
    `即將上傳 ${entries.length} 個檔案，總大小 ${formatBytes(totalBytes)}。是否開始？`
  );
  if (!confirmed) {
    setText(uploadResult, "已取消上傳");
    return;
  }

  setUploadingState(true);
  setText(uploadResult, "上傳中...");

  for (const entry of entries) {
    entry.status = "uploading";
    entry.progress = 0;
    entry.error = null;
  }
  renderUploadList();

  try {
    const response = await uploadBatchFiles(files, (percent) => {
      updateOverallProgress(percent);
      for (const entry of entries) {
        entry.progress = percent;
      }
      renderUploadList();
    });

    const itemByInput = new Map(
      (response.items || []).map((item) => [String(item.input_value || ""), item])
    );

    for (const entry of entries) {
      const matched = itemByInput.get(entry.file.name);
      if (matched && matched.status === "ingested") {
        entry.status = "success";
        entry.progress = 100;
      } else {
        entry.status = "failed";
        entry.progress = 100;
        entry.error = matched?.error || "Unknown failure";
      }
    }

    updateOverallProgress(100);
    renderUploadList();
    setText(uploadResult, pretty(summarizeBatch(response)));
  } catch (error) {
    for (const entry of entries) {
      entry.status = "failed";
      entry.error = error.message;
      entry.progress = 100;
    }
    updateOverallProgress(0);
    renderUploadList();
    setText(uploadResult, `Error: ${error.message}`);
  } finally {
    setUploadingState(false);
  }
};

urlForm?.addEventListener("submit", async (event) => {
  event.preventDefault();
  const urls = parseLines(urlInput?.value);
  if (!urls.length) {
    setText(urlResult, "請至少輸入一筆 URL");
    return;
  }
  try {
    setText(urlResult, "批次匯入中...");
    const data = await postJson("/api/v1/notes/from-url/batch", { urls });
    setText(urlResult, pretty(summarizeBatch(data)));
  } catch (error) {
    setText(urlResult, `Error: ${error.message}`);
  }
});

pathForm?.addEventListener("submit", async (event) => {
  event.preventDefault();
  const filePaths = parseLines(fileInput?.value);
  const folderPaths = parseLines(folderInput?.value);
  if (!filePaths.length && !folderPaths.length) {
    setText(pathResult, "請至少輸入一筆檔案路徑或資料夾路徑");
    return;
  }

  try {
    setText(pathResult, "批次匯入中...");
    const includeExtensions = parseExtensions(extInput?.value);
    const data = await postJson("/api/v1/notes/from-file/batch", {
      file_paths: filePaths,
      folder_paths: folderPaths,
      recursive: Boolean(recursiveInput?.checked),
      include_extensions: includeExtensions,
    });
    setText(pathResult, pretty(summarizeBatch(data)));
  } catch (error) {
    setText(pathResult, `Error: ${error.message}`);
  }
});

uploadInput?.addEventListener("change", (event) => {
  addFiles(event.target.files);
  uploadInput.value = "";
});

folderUploadInput?.addEventListener("change", (event) => {
  addFiles(event.target.files);
  folderUploadInput.value = "";
});

dropzone?.addEventListener("dragover", (event) => {
  event.preventDefault();
  dropzone.classList.add("drag-over");
});

dropzone?.addEventListener("dragleave", () => {
  dropzone.classList.remove("drag-over");
});

dropzone?.addEventListener("drop", (event) => {
  event.preventDefault();
  dropzone.classList.remove("drag-over");
  addFiles(event.dataTransfer?.files);
});

uploadSubmit?.addEventListener("click", uploadPendingFiles);
uploadClear?.addEventListener("click", () => {
  pendingUploads.clear();
  updateOverallProgress(0);
  renderUploadList();
  setText(uploadResult, "");
});

updateOverallProgress(0);
renderUploadList();
