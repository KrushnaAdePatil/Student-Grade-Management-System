/* ==========================================================================
   Student Grade Management System - Frontend Controller
   ========================================================================== */

(function () {
  "use strict";

  // Sidebar toggle for smaller screens
  const sidebar = document.getElementById("sidebar");
  const menuBtn = document.getElementById("mobileMenuBtn");
  if (menuBtn && sidebar) {
    menuBtn.addEventListener("click", () => sidebar.classList.toggle("open"));
  }

  // Toast notifications
  window.showToast = function (message, type = "success") {
    const container = document.getElementById("toastContainer");
    if (!container) return;
    const toast = document.createElement("div");
    toast.className = `toast ${type}`;
    toast.textContent = message;
    container.appendChild(toast);
    setTimeout(() => {
      toast.style.opacity = "0";
      toast.style.transition = "opacity 0.25s ease";
      setTimeout(() => toast.remove(), 260);
    }, 3400);
  };

  // JSON fetch helper
  window.apiRequest = async function (url, method = "GET", body = null) {
    const opts = {
      method,
      headers: { "Content-Type": "application/json" },
    };
    if (body !== null) {
      opts.body = JSON.stringify(body);
    }
    const res = await fetch(url, opts);
    let data = {};
    try {
      data = await res.json();
    } catch (_) {
      data = {};
    }
    if (!res.ok) {
      throw new Error(data.error || `Request failed (${res.status})`);
    }
    return data;
  };

  // Modal helpers
  window.openModal = function (id) {
    const el = document.getElementById(id);
    if (el) el.classList.add("open");
  };

  window.closeModal = function (id) {
    const el = document.getElementById(id);
    if (el) el.classList.remove("open");
  };

  document.addEventListener("click", (e) => {
    if (e.target.classList.contains("modal-backdrop")) {
      e.target.classList.remove("open");
    }
  });

  // ------------------------------------------------------------------------
  // Student Add / Edit / Delete
  // ------------------------------------------------------------------------
  const studentModal = document.getElementById("studentModal");
  const studentForm = document.getElementById("studentForm");

  window.openAddStudentModal = function () {
    if (!studentForm) return;
    studentForm.reset();
    document.getElementById("studentIdField").value = "";
    document.getElementById("studentModalTitle").textContent = "Add New Student Profile";
    document.getElementById("studentFormError").style.display = "none";
    openModal("studentModal");
  };

  window.openEditStudentModal = async function (studentId) {
    if (!studentForm) return;
    try {
      const { student } = await apiRequest(`/api/students/${studentId}`);
      document.getElementById("studentIdField").value = student.id;
      document.getElementById("studentRollField").value = student.roll_number || "";
      document.getElementById("studentNameField").value = student.full_name || "";
      document.getElementById("studentEmailField").value = student.email || "";
      document.getElementById("studentPhoneField").value = student.phone || "";
      document.getElementById("studentGenderField").value = student.gender || "Not Specified";
      document.getElementById("studentDobField").value = student.date_of_birth || "";
      document.getElementById("studentClassField").value = student.class_name || "";
      document.getElementById("studentDeptField").value = student.department || "";
      document.getElementById("studentGuardianField").value = student.guardian_name || "";
      document.getElementById("studentStatusField").value = student.status || "Active";
      document.getElementById("studentAddressField").value = student.address || "";
      document.getElementById("studentNotesField").value = student.notes || "";
      document.getElementById("studentModalTitle").textContent = `Edit Profile: ${student.full_name}`;
      document.getElementById("studentFormError").style.display = "none";
      openModal("studentModal");
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  if (studentForm && studentModal) {
    studentForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const errBox = document.getElementById("studentFormError");
      errBox.style.display = "none";
      const studentId = document.getElementById("studentIdField").value;

      const payload = {
        roll_number: document.getElementById("studentRollField").value,
        full_name: document.getElementById("studentNameField").value,
        email: document.getElementById("studentEmailField").value,
        phone: document.getElementById("studentPhoneField").value,
        gender: document.getElementById("studentGenderField").value,
        date_of_birth: document.getElementById("studentDobField").value,
        class_name: document.getElementById("studentClassField").value,
        department: document.getElementById("studentDeptField").value,
        guardian_name: document.getElementById("studentGuardianField").value,
        status: document.getElementById("studentStatusField").value,
        address: document.getElementById("studentAddressField").value,
        notes: document.getElementById("studentNotesField").value,
      };

      try {
        if (studentId) {
          await apiRequest(`/api/students/${studentId}`, "PUT", payload);
          showToast("Student profile updated.");
        } else {
          await apiRequest("/api/students", "POST", payload);
          showToast("New student profile added.");
        }
        closeModal("studentModal");
        setTimeout(() => window.location.reload(), 350);
      } catch (err) {
        errBox.textContent = err.message;
        errBox.style.display = "block";
      }
    });
  }

  window.deleteStudent = async function (studentId, fullName) {
    if (!confirm(`Delete student "${fullName}" and all of their recorded scores? This cannot be undone.`)) {
      return;
    }
    try {
      const res = await apiRequest(`/api/students/${studentId}`, "DELETE");
      showToast(res.message || "Student deleted.");
      setTimeout(() => {
        if (window.location.pathname.startsWith("/students/")) {
          window.location.href = "/students";
        } else {
          window.location.reload();
        }
      }, 350);
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  // ------------------------------------------------------------------------
  // Subject Add / Edit / Delete
  // ------------------------------------------------------------------------
  const subjectForm = document.getElementById("subjectForm");

  window.openAddSubjectModal = function () {
    if (!subjectForm) return;
    subjectForm.reset();
    document.getElementById("subjectIdField").value = "";
    document.getElementById("subjectMaxField").value = "100";
    document.getElementById("subjectPassField").value = "40";
    document.getElementById("subjectCreditsField").value = "3";
    document.getElementById("subjectModalTitle").textContent = "Add New Subject";
    document.getElementById("subjectFormError").style.display = "none";
    openModal("subjectModal");
  };

  window.openEditSubjectModal = function (subject) {
    if (!subjectForm) return;
    document.getElementById("subjectIdField").value = subject.id;
    document.getElementById("subjectCodeField").value = subject.subject_code;
    document.getElementById("subjectNameField").value = subject.subject_name;
    document.getElementById("subjectMaxField").value = subject.max_marks;
    document.getElementById("subjectPassField").value = subject.passing_marks;
    document.getElementById("subjectCreditsField").value = subject.credits;
    document.getElementById("subjectDeptField").value = subject.department || "";
    document.getElementById("subjectModalTitle").textContent = `Edit Subject: ${subject.subject_code}`;
    document.getElementById("subjectFormError").style.display = "none";
    openModal("subjectModal");
  };

  if (subjectForm) {
    subjectForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const errBox = document.getElementById("subjectFormError");
      errBox.style.display = "none";
      const subjectId = document.getElementById("subjectIdField").value;

      const payload = {
        subject_code: document.getElementById("subjectCodeField").value,
        subject_name: document.getElementById("subjectNameField").value,
        max_marks: document.getElementById("subjectMaxField").value,
        passing_marks: document.getElementById("subjectPassField").value,
        credits: document.getElementById("subjectCreditsField").value,
        department: document.getElementById("subjectDeptField").value,
      };

      try {
        if (subjectId) {
          await apiRequest(`/api/subjects/${subjectId}`, "PUT", payload);
          showToast("Subject updated successfully.");
        } else {
          await apiRequest("/api/subjects", "POST", payload);
          showToast("Subject added successfully.");
        }
        closeModal("subjectModal");
        setTimeout(() => window.location.reload(), 350);
      } catch (err) {
        errBox.textContent = err.message;
        errBox.style.display = "block";
      }
    });
  }

  window.deleteSubject = async function (subjectId, subjectName) {
    if (!confirm(`Delete subject "${subjectName}"? Any scores recorded for this subject will also be removed.`)) {
      return;
    }
    try {
      const res = await apiRequest(`/api/subjects/${subjectId}`, "DELETE");
      showToast(res.message || "Subject deleted.");
      setTimeout(() => window.location.reload(), 350);
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  // ------------------------------------------------------------------------
  // Single Score Entry Add / Edit / Delete
  // ------------------------------------------------------------------------
  const scoreForm = document.getElementById("scoreForm");

  window.openScoreModal = function (studentId, subjectId = "", marks = "", remarks = "") {
    if (!scoreForm) return;
    document.getElementById("scoreStudentIdField").value = studentId;
    document.getElementById("scoreSubjectSelect").value = subjectId || "";
    document.getElementById("scoreMarksField").value = marks !== "" && marks !== null ? marks : "";
    document.getElementById("scoreRemarksField").value = remarks || "";
    document.getElementById("scoreFormError").style.display = "none";
    openModal("scoreModal");
  };

  if (scoreForm) {
    scoreForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const errBox = document.getElementById("scoreFormError");
      errBox.style.display = "none";

      const payload = {
        student_id: document.getElementById("scoreStudentIdField").value,
        subject_id: document.getElementById("scoreSubjectSelect").value,
        marks_obtained: document.getElementById("scoreMarksField").value,
        remarks: document.getElementById("scoreRemarksField").value,
      };

      try {
        const res = await apiRequest("/api/scores", "POST", payload);
        showToast(res.message || "Score saved.");
        closeModal("scoreModal");
        setTimeout(() => window.location.reload(), 300);
      } catch (err) {
        errBox.textContent = err.message;
        errBox.style.display = "block";
      }
    });
  }

  window.deleteScoreEntry = async function (scoreId, subjectName) {
    if (!confirm(`Remove score entry for "${subjectName}"?`)) return;
    try {
      const res = await apiRequest(`/api/scores/${scoreId}`, "DELETE");
      showToast(res.message || "Score entry removed.");
      setTimeout(() => window.location.reload(), 300);
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  // ------------------------------------------------------------------------
  // Bulk Score Matrix Save (Marks & Scores Page)
  // ------------------------------------------------------------------------
  const bulkScoreForm = document.getElementById("bulkScoreForm");
  if (bulkScoreForm) {
    bulkScoreForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const studentId = bulkScoreForm.dataset.studentId;
      const errBox = document.getElementById("bulkScoreError");
      errBox.style.display = "none";

      const entries = [];
      bulkScoreForm.querySelectorAll("tr[data-subject-id]").forEach((row) => {
        const subjectId = Number(row.dataset.subjectId);
        const marksInput = row.querySelector(".bulk-marks-input");
        const remarksInput = row.querySelector(".bulk-remarks-input");
        entries.push({
          subject_id: subjectId,
          marks_obtained: marksInput.value,
          remarks: remarksInput ? remarksInput.value : "",
        });
      });

      try {
        const res = await apiRequest("/api/scores/bulk", "POST", {
          student_id: Number(studentId),
          entries,
        });
        showToast(res.message || "All subject marks updated.");
        setTimeout(() => window.location.reload(), 350);
      } catch (err) {
        errBox.textContent = err.message;
        errBox.style.display = "block";
      }
    });
  }
})();
