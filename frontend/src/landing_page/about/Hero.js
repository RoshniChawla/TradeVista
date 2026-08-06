import React from "react";

function Hero() {
  return (
    <div className="container">
      <div className="row p-5 mt-5 mb-5">
        <h1 className="fs-2 text-center">
          Building the future of stock market simulation
          <br />
          through technology, learning, and innovation.
        </h1>
      </div>

      <div
        className="row p-5 mt-5 border-top text-muted"
        style={{ lineHeight: "1.8", fontSize: "1.2em" }}
      >
        <div className="col-lg-6 p-4">
          <p>
            TradeVista is a modern stock market simulation and portfolio
            management platform designed to help users explore investing,
            understand market trends, and manage virtual portfolios through an
            intuitive trading experience.
          </p>

          <p>
            Built using React, Node.js, Express, and MongoDB, TradeVista
            combines a responsive user interface with a secure backend to
            deliver a seamless full-stack trading platform.
          </p>

          <p>
            The project focuses on providing an engaging learning experience
            while demonstrating modern web development practices, scalable
            architecture, and data-driven financial visualizations.
          </p>
        </div>

        <div className="col-lg-6 p-4">
          <p>
            TradeVista continues to evolve with features such as personalized
            portfolios, secure authentication, interactive dashboards, and
            portfolio analytics.
          </p>

          <p>
            The next phase of the platform introduces real-time market data,
            AI-powered investment insights, advanced watchlists, and enhanced
            portfolio tracking to create a more realistic trading experience.
          </p>

          <p>
            Whether you're learning about the stock market or exploring
            full-stack application development, TradeVista is built to bridge
            technology with finance in a simple and interactive way.
          </p>
        </div>
      </div>
    </div>
  );
}

export default Hero;