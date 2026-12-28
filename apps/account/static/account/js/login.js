console.log("LOGIN SCRIPT STARTED");
    const phoneStep = document.getElementById("phone-step");
    const otpStep = document.getElementById("otp-step");

    const phoneForm = document.getElementById("phone-form");
    const otpForm = document.getElementById("otp-form");

    const phoneInput = document.getElementById("phone");
    const otpInput = document.getElementById("otp");

    const displayPhone = document.getElementById("display-phone");
    const editPhone = document.getElementById("edit-phone");

    const resendTimer = document.getElementById("resend-timer");
    const resendButton = document.getElementById("resend-code");

    const sendOtpUrl = "/account/send-otp/";
    const verifyOtpUrl = "/account/verify-otp/";

    let timerInterval;
    let remainingTime = 60;
    let currentPhone = "";

    function getCsrfToken() {
        return document.querySelector(
            '[name=csrfmiddlewaretoken]'
        ).value;
    }

    async function postRequest(url, data) {
        const response = await fetch(url, {
            method: "POST",
            headers: {
                "X-CSRFToken": getCsrfToken(),
                "Content-Type": "application/x-www-form-urlencoded",
            },
            body: new URLSearchParams(data),
            credentials: "same-origin",
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(
                result.message || "خطایی رخ داده است."
            );
        }

        return result;
    }

    function showMessage(message, type = "error") {
        let messageBox = document.getElementById("auth-message");

        if (!messageBox) {
            messageBox = document.createElement("div");
            messageBox.id = "auth-message";
            messageBox.style.cssText = `
                padding: 12px;
                margin-bottom: 18px;
                border-radius: 8px;
                font-size: 13px;
                text-align: center;
            `;

            document.querySelector(".auth-card").prepend(messageBox);
        }

        messageBox.textContent = message;

        if (type === "success") {
            messageBox.style.background = "#e8f5e9";
            messageBox.style.color = "#2e7d32";
        } else {
            messageBox.style.background = "#ffebee";
            messageBox.style.color = "#c62828";
        }
    }

    function clearMessage() {
        const messageBox = document.getElementById("auth-message");

        if (messageBox) {
            messageBox.remove();
        }
    }

    function showPhoneStep() {
        clearInterval(timerInterval);

        otpStep.classList.remove("active");
        phoneStep.classList.add("active");

        otpInput.value = "";
        phoneInput.focus();

        clearMessage();
    }

    function showOtpStep() {
        phoneStep.classList.remove("active");
        otpStep.classList.add("active");

        displayPhone.textContent = currentPhone;

        otpInput.value = "";
        otpInput.focus();

        clearMessage();
        startTimer(60);
    }

    function startTimer(seconds) {
        clearInterval(timerInterval);

        remainingTime = seconds;
        resendButton.disabled = true;

        updateTimer();

        timerInterval = setInterval(() => {
            remainingTime--;

            updateTimer();

            if (remainingTime <= 0) {
                clearInterval(timerInterval);

                resendTimer.textContent =
                    "اکنون می‌توانید کد را مجدداً دریافت کنید.";

                resendButton.disabled = false;
            }

        }, 1000);
    }

    function updateTimer() {
        const minutes = Math.floor(remainingTime / 60);
        const seconds = remainingTime % 60;

        resendTimer.textContent =
            `ارسال مجدد کد تا ${String(minutes).padStart(2, "0")}:${String(seconds).padStart(2, "0")}`;
    }

    console.log("PHONE FORM:", phoneForm);
    phoneForm.addEventListener("submit", async function(event) {
        event.preventDefault();

        clearMessage();

        const phone = phoneInput.value.trim();

        if (!/^09\d{9}$/.test(phone)) {
            showMessage("لطفاً یک شماره موبایل معتبر وارد کنید.");
            return;
        }

        const submitButton = phoneForm.querySelector(
            'button[type="submit"]'
        );

        submitButton.disabled = true;

        try {
            const result = await postRequest(sendOtpUrl, {
                phone: phone,
            });

            currentPhone = phone;

            showOtpStep();

            startTimer(result.resend_after);

            showMessage(result.message, "success");

        } catch (error) {
            showMessage(error.message);

        } finally {
            submitButton.disabled = false;
        }
    });

    editPhone.addEventListener("click", showPhoneStep);

    resendButton.addEventListener("click", async function() {
        if (resendButton.disabled) return;

        clearMessage();
        resendButton.disabled = true;

        try {
            const result = await postRequest(sendOtpUrl, {
                phone: currentPhone,
            });

            startTimer(result.resend_after);

            showMessage(result.message, "success");

        } catch (error) {
            showMessage(error.message);
            startTimer(5);
        }
    });

    otpForm.addEventListener("submit", async function(event) {
        event.preventDefault();

        clearMessage();

        const code = otpInput.value.trim();

        if (!/^\d{6}$/.test(code)) {
            showMessage("کد تأیید باید ۶ رقم باشد.");
            return;
        }

        const submitButton = otpForm.querySelector(
            'button[type="submit"]'
        );
        submitButton.disabled = true;
        try {
            const nextUrl = new URLSearchParams(
                window.location.search
            ).get("next") || "/";

            const result = await postRequest(verifyOtpUrl, {
                phone: currentPhone,
                code: code,
                next: nextUrl,
            });
            showMessage(result.message, "success");
            window.location.href = result.redirect_url;
        } catch (error) {
            showMessage(error.message);
            otpInput.value = "";
            otpInput.focus();

        } finally {
            submitButton.disabled = false;
        }
    });
    phoneInput.addEventListener("input", function() {
        this.value = this.value.replace(/\D/g, "").slice(0, 11);
    });
    otpInput.addEventListener("input", function() {
        this.value = this.value.replace(/\D/g, "").slice(0, 6);
    });