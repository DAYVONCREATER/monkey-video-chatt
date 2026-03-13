const express = require('express');
const http = require('http');
const socketIo = require('socket.io');
const path = require('path');

const app = express();
const server = http.createServer(app);
const io = socketIo(server, {
  cors: {
    origin: "*",
    methods: ["GET", "POST"]
  }
});

app.use(express.static(path.join(__dirname)));

let waitingUsers = [];

io.on('connection', (socket) => {
  console.log('User connected:', socket.id);

  socket.on('join', () => {
    if (waitingUsers.length > 0) {
      const partner = waitingUsers.pop();
      socket.partner = partner;
      partner.partner = socket;

      socket.emit('matched', partner.id);
      partner.emit('matched', socket.id);
    } else {
      waitingUsers.push(socket);
      socket.emit('waiting');
    }
  });

  socket.on('signal', (data) => {
    if (socket.partner) {
      socket.partner.emit('signal', data);
    }
  });

  socket.on('disconnect', () => {
    console.log('User disconnected:', socket.id);
    if (waitingUsers.includes(socket)) {
      waitingUsers = waitingUsers.filter(user => user !== socket);
    }
    if (socket.partner) {
      socket.partner.emit('partnerDisconnected');
      socket.partner.partner = null;
    }
  });

  socket.on('leave', () => {
    if (socket.partner) {
      socket.partner.emit('partnerDisconnected');
      socket.partner.partner = null;
      socket.partner = null;
    }
    if (!waitingUsers.includes(socket)) {
      waitingUsers.push(socket);
    }
  });
});

const PORT = process.env.PORT || 3000;
server.listen(PORT, () => {
  console.log(`Server running on port ${PORT}`);
});