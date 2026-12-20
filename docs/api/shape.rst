
.. _shape_api:

Shape-related objects
=====================

.. currentmodule:: docx.shape


|InlineShapes| objects
----------------------

.. autoclass:: InlineShapes
   :members:
   :exclude-members: add_picture


|InlineShape| objects
---------------------

The ``width`` and ``height`` property of |InlineShape| provide a length object
that is an instance of |Length|. These instances behave like an int, but also
have built-in units conversion properties, e.g.::

    >>> inline_shape.height
    914400
    >>> inline_shape.height.inches
    1.0

.. autoclass:: InlineShape
   :members: crop_bottom, crop_left, crop_right, crop_top, height, type, width
