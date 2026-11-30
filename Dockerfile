FROM odoo:19.0

USER root
COPY ./requirements.txt .
RUN pip3 install --break-system-packages -r ./requirements.txt
USER odoo
