import React, { useState } from "react";
import axios from "axios";
import { useLocation, useNavigate } from "react-router-dom";

function VerifyOtp() {
  const location = useLocation();
  const navigate = useNavigate();

  const role = location.state?.role || "user";
  const userEmail = location.state?.userEmail || "";

  const [otp, setOtp] = useState("");

  const [message, setMessage] = useState("");
  const [alertType, setAlertType] = useState("");
  const [loading, setLoading] = useState(false);

  if (!userEmail) {
    return (
      <div className="container mt-5">
        <div className="alert alert-danger">
          Invalid access. Please register first.
        </div>
      </div>
    );
  }

  async function handleSubmit(e) {
    e.preventDefault();

    setLoading(true);

    try {
      const url =
        role === "admin"
          ? "http://localhost:5000/admin/otpverify"
          : "http://localhost:5000/user/otpverify";

      const payload = {
        otp: otp,
        userEmail: userEmail
      };

      const res = await axios.post(url, payload, {
        headers: {
          "Content-Type": "application/json"
        }
      });

      setMessage(
        res.data.message || "Verification Successful"
      );

      setAlertType("success");

      setTimeout(() => {
        navigate("/login", {
          state: { role }
        });
      }, 1500);

    } catch (error) {
      setMessage(
        error.response?.data?.message || "Invalid OTP"
      );

      setAlertType("danger");

    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <link
        href="https://cdn.jsdelivr.net/npm/bootstrap@5.0.2/dist/css/bootstrap.min.css"
        rel="stylesheet"
      />

      <style>{`
        .otp-page {
          min-height: 100vh;
          background: #f1f5f9;
          display: flex;
          justify-content: center;
          align-items: center;
          padding: 20px;
        }

        .otp-card {
          width: 100%;
          max-width: 450px;
          background: white;
          padding: 40px;
          border-radius: 20px;
          box-shadow: 0 8px 20px rgba(0,0,0,0.1);
        }

        .otp-title {
          text-align: center;
          font-size: 36px;
          font-weight: bold;
          color: #0f172a;
          margin-bottom: 30px;
        }

        .form-label {
          font-weight: 600;
          color: #334155;
        }

        .form-control {
          border-radius: 10px;
          padding: 12px;
        }

        .verify-btn {
          width: 100%;
          background: #0f172a;
          color: white;
          border: none;
          padding: 14px;
          border-radius: 10px;
          font-size: 18px;
          font-weight: 600;
          transition: 0.3s;
        }

        .verify-btn:hover {
          background: #38bdf8;
        }

        .verify-btn:disabled {
          opacity: 0.6;
          cursor: not-allowed;
        }

        @media(max-width:768px) {
          .otp-card {
            padding: 25px;
          }

          .otp-title {
            font-size: 28px;
          }
        }
      `}</style>

      <div className="otp-page">
        <div className="otp-card">

          <h1 className="otp-title">
            Verify OTP
          </h1>

          <p className="text-center text-muted">
            {role === "admin"
              ? "Admin Verification"
              : "User Verification"}
          </p>

          <p className="text-center text-muted">
            OTP sent to: {userEmail}
          </p>

          {message && (
            <div className={`alert alert-${alertType}`}>
              {message}
            </div>
          )}

          <form onSubmit={handleSubmit}>

            <div className="mb-4">
              <label className="form-label">
                Enter OTP
              </label>

              <input
                type="text"
                name="otp"
                className="form-control"
                placeholder="Enter OTP"
                value={otp}
                onChange={(e) => setOtp(e.target.value)}
                required
              />
            </div>

            <button
              type="submit"
              className="verify-btn"
              disabled={loading}
            >
              {loading ? "Verifying..." : "Verify OTP"}
            </button>

          </form>

        </div>
      </div>
    </>
  );
}

export default VerifyOtp;