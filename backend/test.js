const mongoose = require("mongoose");

const uri =
  "mongodb+srv://roshnichawla2006_db_user:QpVBRRDqeV13g570@tradevistacluster.hgxfrld.mongodb.net/TradeVista?retryWrites=true&w=majority&appName=TradeVistaCluster";

mongoose
  .connect(uri)
  .then(() => {
    console.log("✅ Connected successfully");
    process.exit(0);
  })
  .catch((err) => {
    console.error("❌ Connection failed");
    console.error(err);
    process.exit(1);
  });