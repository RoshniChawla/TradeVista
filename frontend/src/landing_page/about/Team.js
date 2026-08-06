import React from "react";

function Team() {
  return (
    <div className="container">
      <div className="row p-3 mt-5 border-top">
        <h1 className="text-center">Developer</h1>
      </div>

      <div
        className="row p-3 text-muted"
        style={{ lineHeight: "1.8", fontSize: "1.15em" }}
      >
        <div className="col-lg-6 p-3 text-center">
          <img
            src="media/images/roshni.png"
            alt="Roshni Chawla"
            style={{
  width: "240px",
  height: "280px",
  objectFit: "cover",
  borderRadius: "50%",
  boxShadow: "0 12px 35px rgba(0,0,0,0.15)",
}}
          />
          <h4 className="mt-4">Roshni Chawla</h4>
          <h6>Full Stack Developer • AI & ML Student</h6>
        </div>

        <div className="col-lg-6 p-3">
          <p>
            TradeVista is a full-stack stock market simulation platform
            developed as a personal project to explore modern web technologies,
            secure authentication, portfolio management, and financial data
            visualization.
          </p>

          <p>
            The platform is built using React, Node.js, Express.js, MongoDB,
            JWT Authentication, and Chart.js, with a strong focus on clean
            architecture and scalable design.
          </p>

          <p>
            TradeVista 2.0 is currently under development and will introduce
            live market data, AI-powered insights, advanced portfolio analytics,
            personalized watchlists, and several new features.
          </p>

          <p>
            Connect on{" "}
            <a
              href="https://github.com/RoshniChawla"
              target="_blank"
              rel="noreferrer"
              className="text-decoration-none"
            >
              GitHub
            </a>
            {" | "}
            <a
              href="https://www.linkedin.com/in/roshnichawla25/"
              target="_blank"
              rel="noreferrer"
              className="text-decoration-none"
            >
              LinkedIn
            </a>
          </p>
        </div>
      </div>
    </div>
  );
}

export default Team;