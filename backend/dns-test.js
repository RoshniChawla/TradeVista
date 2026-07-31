const dns = require("dns");

dns.resolveSrv(
  "_mongodb._tcp.tradevistacluster.hgxfrld.mongodb.net",
  (err, addresses) => {
    if (err) {
      console.error("resolveSrv Error:");
      console.error(err);
    } else {
      console.log(addresses);
    }
  }
);