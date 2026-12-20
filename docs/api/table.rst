
.. _table_api:

Table objects
================

Use ``add_table()`` on a |Document| to create a table or on a |_Cell| to
nest a table inside another table. Both methods accept a table style name
or a table style object::

    cell = document.add_table(rows=1, cols=1).cell(0, 0)
    nested_table = cell.add_table(rows=2, cols=3, style="Table Grid")


.. currentmodule:: docx.table


|Table| objects
---------------

.. autoclass:: Table
   :members:
   :exclude-members: table


|_Cell| objects
------------------------

.. autoclass:: _Cell
   :inherited-members: 
   :members:
   :exclude-members: part


|_Row| objects
--------------

.. autoclass:: _Row
   :members:


|_Column| objects
-----------------

.. autoclass:: _Column
   :members:


|_Rows| objects
---------------

.. autoclass:: _Rows
   :members:


|_Columns| objects
------------------

.. autoclass:: _Columns
   :members:
