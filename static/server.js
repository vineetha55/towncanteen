// Node.js server (Express + escpos)
const express = require('express');
const bodyParser = require('body-parser');
const cors = require('cors');
const escpos = require('escpos');
escpos.USB = require('escpos-usb');

const app = express();
app.use(cors());
app.use(bodyParser.json());

app.post('/print', async (req, res) => {
    const { cart, subtotal, gst, netTotal, paymentMethod } = req.body;
    try {
        const device = new escpos.USB();
        const printer = new escpos.Printer(device);

        device.open(() => {
            printer
                .align('CT').style('B').size(1,1)
                .text("TOWN CANTEEN")
                .text("------------------------------")
                .align('LT');

            cart.forEach(item => {
                printer.text(`${item.name} x${item.qty}   ₹${(item.price*item.qty).toFixed(2)}`);
            });

            printer.text("------------------------------");
            printer.text(`Subtotal: ₹${subtotal.toFixed(2)}`);
            printer.text(`Total: ₹${netTotal.toFixed(2)}`);
            printer.text(`Payment: ${paymentMethod}`);
            printer.text("------------------------------");
            printer.align('CT').text("Thank You!").cut().close();

            res.json({ success:true });
        });
    } catch (err) {
        res.status(500).json({ success:false, error: err.message });
    }
});

app.listen(3000, () => console.log("Printer server running on port 3000"));
