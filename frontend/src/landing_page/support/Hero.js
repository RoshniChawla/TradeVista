import React from "react";

function Hero() {
  return (
    <section className="container-fluid" id="supportHero">
  <div className="container">

    <div
      className="d-flex justify-content-between align-items-center pt-5"
      id="supportWrapper"
    >
      <h4>Support Portal</h4>
      <a href="/">Track Tickets</a>
    </div>

    <div className="row pt-5 pb-5">
      <div className="col-lg-7">
        <h1 className="fs-3">
          Search for an answer or browse help topics to create a ticket
        </h1>

        <input placeholder="Eg. how do I activate F&O" />

        <div className="d-flex flex-wrap gap-3 mt-3">
          <a href="/">Track account opening</a>
          <a href="/">Track segment activation</a>
          <a href="/">Intraday margins</a>
          <a href="/">TradeVista Dashboard user manual</a>
        </div>
      </div>

      <div className="col-lg-5 ps-lg-5">
        <h1 className="fs-3">Featured</h1>

        <ol>
          <li>
            <a href="/">Current Takeovers and Delisting - January 2024</a>
          </li>
          <li>
            <a href="/">Latest Intraday leverages - MIS & CO</a>
          </li>
        </ol>
      </div>
    </div>

  </div>
</section>
  );
}

export default Hero;