import React from "react";

function Universe() {
  return (
    <div className="container mt-5">
      <div className="row text-center">
        <h1 className="mb-3">The TradeVista Universe</h1>
        <p className="text-muted">
          Extend your trading and investment experience even further with our
          partner platforms
        </p>

        <div className="col-md-4 p-4 mt-4">
          <img
            src="media/images/smallcaseLogo.png"
            alt="Smallcase"
            style={{ width: "55%" }}
          />
          <p className="text-muted mt-3">
            Thematic investment platform
          </p>
        </div>

        <div className="col-md-4 p-4 mt-4">
          <img
            src="media/images/streakLogo.png"
            alt="Streak"
            style={{ width: "45%" }}
          />
          <p className="text-muted mt-3">
            Algo & strategy platform
          </p>
        </div>

        <div className="col-md-4 p-4 mt-4">
          <img
            src="media/images/sensibullLogo.svg"
            alt="Sensibull"
            style={{ width: "50%" }}
          />
          <p className="text-muted mt-3">
            Options trading platform
          </p>
        </div>

        <div className="col-md-4 p-4 mt-4">
          <img
            src="media/images/zerodhaFundhouse.png"
            alt="Zerodha Fund House"
            style={{ width: "60%" }}
          />
          <p className="text-muted mt-3">
            Asset management
          </p>
        </div>

        <div className="col-md-4 p-4 mt-4">
          <img
            src="media/images/goldenpiLogo.png"
            alt="GoldenPi"
            style={{ width: "45%" }}
          />
          <p className="text-muted mt-3">
            Bonds trading platform
          </p>
        </div>

        <div className="col-md-4 p-4 mt-4">
          <img
            src="media/images/dittoLogo.png"
            alt="Ditto"
            style={{ width: "35%" }}
          />
          <p className="text-muted mt-3">
            Insurance
          </p>
        </div>

        <button
          className="btn btn-primary mt-4 mb-5"
          style={{ width: "180px", margin: "0 auto" }}
        >
          Sign up now
        </button>
      </div>
    </div>
  );
}

export default Universe;