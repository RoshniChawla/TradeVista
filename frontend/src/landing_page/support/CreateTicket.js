import React from "react";

function CreateTicket() {
  return (
    <div className="container">
      <div className="row py-5">
        <h2 className="mb-5">To create a ticket, select a relevant topic</h2>

        {/* Column 1 */}
        <div className="col-md-4">
          <h4 className="mb-4">
            <i className="fa-solid fa-circle-plus me-2"></i>
            Account Opening
          </h4>

          <p><a href="#" className="text-decoration-none">Online Account Opening</a></p>
          <p><a href="#" className="text-decoration-none">Offline Account Opening</a></p>
          <p><a href="#" className="text-decoration-none">Company, Partnership and HUF Account Opening</a></p>
          <p><a href="#" className="text-decoration-none">NRI Account Opening</a></p>
          <p><a href="#" className="text-decoration-none">Charges at TradeVista</a></p>
          <p><a href="#" className="text-decoration-none">TradeVista IDFC FIRST Bank 3-in-1 Account</a></p>
          <p><a href="#" className="text-decoration-none">Getting Started</a></p>
        </div>

        {/* Column 2 */}
        <div className="col-md-4">
          <h4 className="mb-4">
            <i className="fa-solid fa-user me-2"></i>
            Your TradeVista Account
          </h4>

          <p><a href="#" className="text-decoration-none">Login Credentials</a></p>
          <p><a href="#" className="text-decoration-none">Account Modification and Segment Addition</a></p>
          <p><a href="#" className="text-decoration-none">DP ID and Bank Details</a></p>
          <p><a href="#" className="text-decoration-none">Your Profile</a></p>
          <p><a href="#" className="text-decoration-none">Transfer and Conversion of Shares</a></p>
        </div>

        {/* Column 3 */}
        <div className="col-md-4">
          <h4 className="mb-4">
            <i className="fa-solid fa-chart-column me-2"></i>
            Your TradeVista Account
          </h4>

          <p><a href="#" className="text-decoration-none">Margin/Leverage, Product and Order Types</a></p>
          <p><a href="#" className="text-decoration-none">TradeVista Web and Mobile</a></p>
          <p><a href="#" className="text-decoration-none">Trading FAQs</a></p>
          <p><a href="#" className="text-decoration-none">Corporate Actions</a></p>
          <p><a href="#" className="text-decoration-none">Sentinel</a></p>
          <p><a href="#" className="text-decoration-none">TradeVista API</a></p>
          <p><a href="#" className="text-decoration-none">Pi and other platforms</a></p>
          <p><a href="#" className="text-decoration-none">Stockreports+</a></p>
          <p><a href="#" className="text-decoration-none">GTT</a></p>
        </div>

        <div className="row mt-4 mb-5">
  {/* Funds */}
  <div className="col-md-4">
    <h4 className="mb-4">
      <i className="fa-solid fa-wallet me-2"></i>
      Funds
    </h4>

    <p><a href="#" className="text-decoration-none">Adding Funds</a></p>
    <p><a href="#" className="text-decoration-none">Fund Withdrawal</a></p>
    <p><a href="#" className="text-decoration-none">eMandates</a></p>
    <p><a href="#" className="text-decoration-none">Adding Bank Accounts</a></p>
  </div>

  {/* Console */}
  <div className="col-md-4">
    <h4 className="mb-4">
      <i className="fa-solid fa-chart-line me-2"></i>
      TradeVista Analytics
    </h4>

    <p><a href="#" className="text-decoration-none">Reports</a></p>
    <p><a href="#" className="text-decoration-none">Ledger</a></p>
    <p><a href="#" className="text-decoration-none">Portfolio</a></p>
    <p><a href="#" className="text-decoration-none">60 Day Challenge</a></p>
    <p><a href="#" className="text-decoration-none">IPO</a></p>
    <p><a href="#" className="text-decoration-none">Referral Program</a></p>
  </div>

  {/* Coin */}
  <div className="col-md-4">
    <h4 className="mb-4">
      <i className="fa-solid fa-coins me-2"></i>
      VistaInvest
    </h4>

    <p><a href="#" className="text-decoration-none">Understanding Mutual Funds</a></p>
    <p><a href="#" className="text-decoration-none">About VistaInvest</a></p>
    <p><a href="#" className="text-decoration-none">Buying and Selling through VistaInvest</a></p>
    <p><a href="#" className="text-decoration-none">Starting an SIP</a></p>
    <p><a href="#" className="text-decoration-none">Managing your Portfolio</a></p>
    <p><a href="#" className="text-decoration-none">VistaInvest App</a></p>
    <p><a href="#" className="text-decoration-none">Moving to VistaInvest</a></p>
    <p><a href="#" className="text-decoration-none">Government Securities</a></p>
  </div>
</div>
      
      </div>
    </div>
  );
}

export default CreateTicket;