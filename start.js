'use strict';
// Passenger and LiteSpeed may import their startup file rather than execute it.
const { createApp } = require('./app');
createApp().listen(process.env.PORT || 3000);
