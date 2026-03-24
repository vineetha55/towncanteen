const escpos = require("escpos");
escpos.USB = require("escpos-usb");
const { WebSocketServer } = require("ws");

// WebSocket server (local only)
const wss = new WebSocketServer({ port: 9000 });

console.log("🚀 Printer Server Running on ws://localhost:9000");

// Printer device
let device;
let printer;

// Try to detect USB printer
try {
    device = new escpos.USB();
    printer = new escpos.Printer(device);
    console.log("🖨 USB Printer Detected");
} catch (err) {
    console.log("❌ No USB Printer found: ", err);
}

// Handle WebSocket Connections
wss.on("connection", function (ws) {
    console.log("Client connected");

    ws.on("message", function (msg) {
        const text = msg.toString();
        console.log("Received print request:", text);

        if (!device) {
            console.log("❌ No printer device available");
            return;
        }

        device.open(function () {
            printer
                .text(text)
                .cut()
                .close();
        });
    });
});
