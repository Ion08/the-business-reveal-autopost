const os = require('node:os');
const original = os.networkInterfaces;
os.networkInterfaces = (...args) => {
  try { return original(...args); }
  catch(err) {
    if (err.syscall !== 'uv_interface_addresses') throw err;
    return {lo:[{address:'127.0.0.1',family:'IPv4',internal:true}]};
  }
};
