# Ionbus Flapi

<a href="https://ionbus.info/ionbus_flapi.html"><img src="https://ionbus.info/ionbus_flapi.png" alt="Ionbus Flapi logo" width="210" align="right"></a>

Build web pages and JSON APIs in Python. Turn pandas DataFrames into
interactive grids, add forms and charts, or stream live updates.

## Installation

**We recommend the `all` bundle.** One install covers both quick starts.
It includes FastAPI, Flask and Dash, plus two packages for the example
server. Matplotlib draws the sample charts and openpyxl creates the
Excel report. Both projects default to FastAPI. Robyn is available separately.

```bash
python -m pip install "ionbus-flapi[all]"
```

[Pixi, Conda, Robyn and other installation options](INSTALL.md)

## Quick start

Choose one path below. Run the commands from the directory where you
want to create your project. Both servers use port 5080 by default.

### Copy the example server

Start here to explore working grids, forms, charts and live dashboards.

```bash
python -m ionbus_flapi.setup_project my_demo --example
cd my_demo
python app.py config/local.yaml
```

Open the [example server](http://127.0.0.1:5080/Example_Flapi/).
The project includes a writable copy of the code, sample data and
[walkthroughs](examples/README.md).

### Start with an empty server

```bash
python -m ionbus_flapi.setup_project my_app --empty
cd my_app
python app.py config/local.yaml
```

Open [Hello](http://127.0.0.1:5080/My_App/Hello). Edit `hello()` in
`app.py` to replace the one placeholder page. Change the port, URL prefix
or backend in `config/local.yaml`.

## Learn more

- [Host JavaScript and CSS locally](REFERENCE.md#host-the-browser-libraries-locally)
- [Framework reference](REFERENCE.md)
- [Development roadmap](ROADMAP.md)
