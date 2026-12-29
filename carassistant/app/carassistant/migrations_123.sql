-- the picture at the top of the vehicle passport (media.passport_picture): NULL = no picture (the default), 'auto', 'drawn', or the id of one of the car's photos
ALTER TABLE vehicles ADD COLUMN pass_picture TEXT;
